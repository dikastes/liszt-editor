import logging

from django.core.cache import cache
from django.http import Http404, HttpResponse
from django.shortcuts import render
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from django.views.decorators.http import require_GET
from liszt_util.graphing import (
    DEFAULT_MAX_DEPTH,
    DEFAULT_MAX_NODES,
    GRAPH_STYLE_VERSION,
    GraphRenderingUnavailable,
    build_children_map,
    build_forest_dot,
    default_node_style,
    graphviz_available,
    make_graph_cache_key,
    render_dot_png,
    render_dot_svg,
    strip_svg_prolog,
)

from ..models import (
    Genre,
    Instrument,
    MediumOfPerformance,
    MediumOfPerformanceInstrument,
)

logger = logging.getLogger(__name__)

SVG_TIMEOUT = 60 * 60

# Only entities with a ``parent`` hierarchy (ParentMixin) get a tree.
# ``Work`` has no parent and is intentionally excluded.
ENTITY_CONFIGS = {
    'genre': {
        'model': Genre,
        'update_url_name': 'dmont:genre_update',
        'root_label': _('All genres'),
        'select_related': (),
    },
    'instrument': {
        'model': Instrument,
        'update_url_name': 'dmont:instrument_update',
        'root_label': _('All instruments'),
        'select_related': (),
    },
    'medium_of_performance': {
        'model': MediumOfPerformance,
        'update_url_name': 'dmont:medium_of_performance_update',
        'root_label': _('All media of performance'),
        'select_related': (),
    },
    'medium_of_performance_instrument': {
        'model': MediumOfPerformanceInstrument,
        'update_url_name': 'dmont:medium_of_performance_instrument_update',
        'root_label': _('All medium of performance instruments'),
        'select_related': ('instrument', 'medium_of_performance'),
    },
}

# URL names of the tree views, generated in dmont.urls.
TREE_ENTITIES = tuple(ENTITY_CONFIGS)


def get_entity_config(entity):
    try:
        return ENTITY_CONFIGS[entity]
    except KeyError:
        raise Http404(f'Unknown tree entity: {entity}') from None


def _require_graphviz():
    # Routes are normally replaced by entity_tree_disabled when
    # Graphviz is missing (see dmont.urls); this is a defensive guard
    # for direct view calls.
    if not graphviz_available():
        raise Http404('Tree rendering is unavailable')


def entity_tree_disabled(request, entity):
    """Placeholder for tree routes while Graphviz is unavailable.

    Registered instead of the real tree views (see dmont.urls) so the
    reserved ``graph`` paths return 404 instead of falling through to
    the generic ``<entity>s/<str:type>`` list routes.
    """
    raise Http404('Tree rendering is unavailable')


def _load_tree_data(config):
    queryset = config['model'].objects.all()
    if config['select_related']:
        queryset = queryset.select_related(*config['select_related'])
    # One query for the whole forest; the model Meta ordering defines
    # the sibling order that dot preserves via ordering='out'.
    nodes = list(queryset)
    known_pks = {node.pk for node in nodes}
    children_map = build_children_map(nodes)
    roots = [node for node in nodes if node.parent_id is None or node.parent_id not in known_pks]
    return nodes, roots, children_map


def _node_style(entity, node, depth, is_leaf):
    style = default_node_style(depth, is_leaf=is_leaf)
    style['class'] = f'{style.get("class", "tree-node")} tree-node-{entity}'
    return style


def _load_and_key(entity):
    """Load an entity forest and return data plus its base cache key."""
    config = get_entity_config(entity)
    nodes, roots, children_map = _load_tree_data(config)
    payload = {
        'entity': entity,
        'style_version': GRAPH_STYLE_VERSION,
        'root_label': str(config['root_label']),
        'max_depth': DEFAULT_MAX_DEPTH,
        'max_nodes': DEFAULT_MAX_NODES,
        'nodes': [[node.pk, node.parent_id, str(node)] for node in nodes],
    }
    base_key = make_graph_cache_key(payload, prefix=f'dmont-tree-{entity}')
    return config, nodes, roots, children_map, base_key


def _build_dot(entity, config, roots, children_map):
    return build_forest_dot(
        roots,
        children_fn=lambda node: children_map.get(node.pk, ()),
        label_fn=str,
        url_fn=lambda node: reverse(config['update_url_name'], kwargs={'pk': node.pk}),
        style_fn=lambda node, depth, is_leaf: _node_style(entity, node, depth, is_leaf),
        synthetic_root_label=str(config['root_label']),
        max_depth=DEFAULT_MAX_DEPTH,
        max_nodes=DEFAULT_MAX_NODES,
    )


def get_tree_svg(entity):
    """Return ``(svg, node_count, cache_key)`` for an entity forest."""
    _require_graphviz()
    config, nodes, roots, children_map, base_key = _load_and_key(entity)
    svg_key = f'{base_key}:svg'

    svg = cache.get(svg_key)
    if svg is None:
        dot = _build_dot(entity, config, roots, children_map)
        svg = render_dot_svg(dot)
        cache.set(svg_key, svg, timeout=SVG_TIMEOUT)
    return svg, len(nodes), base_key


def get_tree_png(entity, *, dpi=150):
    """Return ``(png_bytes, node_count, cache_key)`` for an entity forest."""
    _require_graphviz()
    config, nodes, roots, children_map, base_key = _load_and_key(entity)
    png_key = f'{base_key}:png:{dpi}'

    png = cache.get(png_key)
    if png is None:
        dot = _build_dot(entity, config, roots, children_map)
        png = render_dot_png(dot, dpi=dpi)
        cache.set(png_key, png, timeout=SVG_TIMEOUT)
    return png, len(nodes), png_key


def _unavailable_response():
    return HttpResponse(
        _('Tree rendering is currently unavailable.'),
        status=503,
        content_type='text/plain; charset=utf-8',
    )


@require_GET
def entity_tree(request, entity):
    """Full-page tree view with inline (clickable) SVG."""
    config = get_entity_config(entity)
    try:
        svg, node_count, _cache_key = get_tree_svg(entity)
    except GraphRenderingUnavailable:
        logger.exception('Graphviz rendering failed for entity %s', entity)
        return _unavailable_response()

    return render(
        request,
        'dmont/tree.html',
        {
            'active': entity,
            'entity_type': entity,
            'entity': entity,
            'tree_title': str(config['root_label']),
            'node_count': node_count,
            'svg': strip_svg_prolog(svg),
            'svg_url': reverse(f'dmont:{entity}_tree_svg'),
            'png_url': reverse(f'dmont:{entity}_tree_png'),
            'graphviz_available': graphviz_available(),
        },
    )


@require_GET
def entity_tree_svg(request, entity):
    """Raw SVG endpoint for a full entity forest."""
    get_entity_config(entity)
    try:
        svg, _node_count, cache_key = get_tree_svg(entity)
    except GraphRenderingUnavailable:
        logger.exception('Graphviz rendering failed for entity %s', entity)
        return _unavailable_response()

    response = HttpResponse(svg, content_type='image/svg+xml; charset=utf-8')
    response['Cache-Control'] = 'public, max-age=300'
    response['ETag'] = f'"{cache_key.split(":", 1)[-1]}"'
    return response


@require_GET
def entity_tree_png(request, entity):
    """PNG download endpoint for an entity forest."""
    get_entity_config(entity)
    try:
        png, _node_count, cache_key = get_tree_png(entity)
    except GraphRenderingUnavailable:
        logger.exception('Graphviz PNG rendering failed for entity %s', entity)
        return _unavailable_response()

    response = HttpResponse(png, content_type='image/png')
    response['Content-Disposition'] = f'attachment; filename="{entity}-tree.png"'
    response['Cache-Control'] = 'public, max-age=300'
    response['ETag'] = f'"{cache_key.split(":", 1)[-1]}"'
    return response
