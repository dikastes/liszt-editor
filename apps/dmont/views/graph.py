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
    # MediumOfPerformance (Besetzungen) and MediumOfPerformanceInstrument
    # (Besetzungsinstrumente) explicitly get no tree view; their graph
    # paths are registered as 404s in urls.
}

# URL names of the tree views, generated in dmont.urls.
TREE_ENTITIES = tuple(ENTITY_CONFIGS)
DISABLED_TREE_ENTITIES = (
    'medium_of_performance',
    'medium_of_performance_instrument',
)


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


def _load_and_key(entity, *, root_pk=None):
    """Load an entity forest and return data plus its base cache key."""
    config = get_entity_config(entity)
    nodes, roots, children_map = _load_tree_data(config)
    payload = {
        'entity': entity,
        'root_pk': root_pk,
        'style_version': GRAPH_STYLE_VERSION,
        'root_label': str(config['root_label']),
        'max_depth': DEFAULT_MAX_DEPTH,
        'max_nodes': DEFAULT_MAX_NODES,
        'nodes': [[node.pk, node.parent_id, str(node)] for node in nodes],
    }
    base_key = make_graph_cache_key(payload, prefix=f'dmont-tree-{entity}')
    return config, nodes, roots, children_map, base_key


def _build_dot(entity, config, roots, children_map, *, synthetic_root_label=None):
    return build_forest_dot(
        roots,
        children_fn=lambda node: children_map.get(node.pk, ()),
        label_fn=str,
        url_fn=lambda node: reverse(config['update_url_name'], kwargs={'pk': node.pk}),
        style_fn=lambda node, depth, is_leaf: _node_style(entity, node, depth, is_leaf),
        synthetic_root_label=synthetic_root_label,
        max_depth=DEFAULT_MAX_DEPTH,
        max_nodes=DEFAULT_MAX_NODES,
    )


def _subtree_count(root, children_map):
    seen = set()
    stack = [root]
    while stack:
        node = stack.pop()
        if node.pk in seen:
            continue
        seen.add(node.pk)
        stack.extend(children_map.get(node.pk, ()))
    return len(seen)


def _parse_root_pk(request):
    root_param = request.GET.get('root')
    if root_param is None:
        return None
    try:
        return int(root_param)
    except ValueError:
        raise Http404(f'Invalid tree root: {root_param}') from None


def _resolve_tree_selection(entity, root_pk):
    """Load the forest and resolve the selected root (default: first root)."""
    _require_graphviz()
    config, nodes, roots, children_map, base_key = _load_and_key(entity, root_pk=root_pk)

    if root_pk is not None:
        selected_root = next((node for node in nodes if node.pk == root_pk), None)
        if selected_root is None:
            raise Http404(f'Unknown tree root: {root_pk}')
    elif roots:
        selected_root = roots[0]
    else:
        selected_root = None
    return config, nodes, roots, children_map, base_key, selected_root


def _selected_dot(entity, config, roots, children_map, selected_root):
    if selected_root is None:
        return _build_dot(
            entity,
            config,
            roots,
            children_map,
            synthetic_root_label=str(config['root_label']),
        )
    partial_roots = children_map.get(selected_root.pk, [])
    return _build_dot(entity, config, partial_roots, children_map)


def _selected_graph_key(base_key, selected_root, suffix):
    if selected_root is None:
        return f'{base_key}:{suffix}'
    return f'{base_key}:root:{selected_root.pk}:partial:{suffix}'


def get_tree_partial(entity, root_pk=None):
    """Return ``(sections, node_count, cache_key, roots, selected_root)``.

    Only the selected root's partial graph is rendered, and the
    selected root itself is not part of the graph: the forest consists
    of its children subtrees. Without ``root_pk`` the first top-level
    root is selected. An empty forest falls back to a single synthetic
    root section.
    """
    config, nodes, roots, children_map, base_key, selected_root = _resolve_tree_selection(
        entity, root_pk
    )

    if selected_root is None:
        svg_key = _selected_graph_key(base_key, selected_root, 'svg')
        svg = cache.get(svg_key)
        if svg is None:
            dot = _selected_dot(entity, config, roots, children_map, selected_root)
            svg = render_dot_svg(dot)
            cache.set(svg_key, svg, timeout=SVG_TIMEOUT)
        sections = [{'root': None, 'svg': strip_svg_prolog(svg), 'node_count': 0}]
        return sections, len(nodes), base_key, roots, None

    partial_roots = children_map.get(selected_root.pk, [])
    svg_key = _selected_graph_key(base_key, selected_root, 'svg')
    svg = cache.get(svg_key)
    if svg is None:
        if partial_roots:
            dot = _selected_dot(entity, config, roots, children_map, selected_root)
            svg = render_dot_svg(dot)
            cache.set(svg_key, svg, timeout=SVG_TIMEOUT)
        else:
            svg = ''

    sections = [
        {
            'root': selected_root,
            'svg': strip_svg_prolog(svg) if svg else '',
            'node_count': sum(_subtree_count(node, children_map) for node in partial_roots),
        }
    ]
    return sections, len(nodes), base_key, roots, selected_root


def _counts_context():
    """Model counts for the navbar badges (as in DmontContextMixin)."""
    return {
        'genre_count': Genre.objects.count(),
        'instrument_count': Instrument.objects.count(),
        'medium_of_performance_count': MediumOfPerformance.objects.count(),
        'medium_of_performance_instrument_count': MediumOfPerformanceInstrument.objects.count(),
    }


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
    root_pk = _parse_root_pk(request)
    try:
        sections, node_count, _cache_key, roots, selected_root = get_tree_partial(
            entity, root_pk=root_pk
        )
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
            'tree_sections': sections,
            'tree_roots': roots,
            'selected_root': selected_root,
            'graphviz_available': graphviz_available(),
            'is_tree_view': True,
            'tree_toggle_url': reverse(f'dmont:{entity}_list'),
            **_counts_context(),
        },
    )


def entity_graph_not_found(request, entity):
    """Placeholder for the removed graph download paths.

    There is intentionally no SVG/PNG download; the ``graph.svg`` and
    ``graph.png`` paths are reserved as 404s so they cannot fall
    through to the generic ``<entity>s/<str:type>`` list routes.
    """
    raise Http404('Not found')
