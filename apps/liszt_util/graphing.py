"""Generic server-side tree rendering with Graphviz.

The functions in this module deliberately know nothing about Django
models. Callers pass callbacks for children, labels, URLs and styling,
so the same builder can be reused by different apps.
"""

import hashlib
import importlib.util
import json
import shutil
import subprocess
from functools import lru_cache

# Bump whenever the default styling below changes, so cached SVGs that
# were rendered with an older palette are not served any longer.
GRAPH_STYLE_VERSION = '1'

DEFAULT_MAX_DEPTH = 10
DEFAULT_MAX_NODES = 1000

# Pairs of (fill, border) colors per depth, light theme friendly.
DEPTH_COLORS = (
    ('#fef3c7', '#92400e'),
    ('#e0e7ff', '#3730a3'),
    ('#d1fae5', '#065f46'),
    ('#fee2e2', '#991b1b'),
    ('#f3e8ff', '#6b21a8'),
    ('#e0f2fe', '#075985'),
)
ROOT_FILL_COLOR = '#fde68a'
ROOT_BORDER_COLOR = '#92400e'
DEFAULT_FONT_COLOR = '#111827'
DEFAULT_EDGE_COLOR = '#64748b'
TRUNCATED_LABEL = '…'


class GraphRenderingUnavailable(RuntimeError):
    """Raised when the ``dot`` executable cannot render a graph."""


@lru_cache(maxsize=1)
def graphviz_available():
    """Whether the ``graphviz`` package and ``dot`` binary are usable.

    Deliberately cheap and cached for the process lifetime: callers can
    use it to disable tree views entirely (no routes/links) instead of
    failing at render time when Graphviz is not installed.
    """
    return importlib.util.find_spec('graphviz') is not None and shutil.which('dot') is not None


def _import_graphviz():
    try:
        import graphviz
    except ImportError as exc:
        raise GraphRenderingUnavailable('The "graphviz" Python package is not installed.') from exc
    return graphviz


def node_id(node):
    """Return a stable DOT node id for a model instance or raw value."""
    return str(getattr(node, 'pk', node))


def default_node_style(depth, *, is_leaf=False, is_root=False):
    """Return the default DOT attributes for a node at ``depth``."""
    if is_root:
        return {
            'shape': 'diamond',
            'style': 'filled',
            'fillcolor': ROOT_FILL_COLOR,
            'color': ROOT_BORDER_COLOR,
            'fontcolor': DEFAULT_FONT_COLOR,
            'class': 'tree-node tree-root',
        }
    fill_color, border_color = DEPTH_COLORS[depth % len(DEPTH_COLORS)]
    return {
        'shape': 'box',
        'style': 'rounded,filled',
        'fillcolor': fill_color,
        'color': border_color,
        'fontcolor': DEFAULT_FONT_COLOR,
        'class': 'tree-node tree-leaf' if is_leaf else 'tree-node',
    }


def build_children_map(nodes, *, parent_pk_fn=None):
    """Group ``nodes`` by their parent primary key.

    Returns a dict mapping a parent pk to its children in input order.
    With the default ``parent_pk_fn`` the nodes are expected to expose
    ``pk`` and ``parent_id`` attributes (regular Django models).
    """
    if parent_pk_fn is None:
        parent_pk_fn = lambda node: node.parent_id  # noqa: E731
    children_map = {}
    for node in nodes:
        children_map.setdefault(parent_pk_fn(node), []).append(node)
    return children_map


def make_graph_cache_key(payload, *, prefix='tree-graph'):
    """Build a cache key from a JSON-serializable payload."""
    if isinstance(payload, (bytes, bytearray)):
        raw = bytes(payload)
    elif isinstance(payload, str):
        raw = payload.encode()
    else:
        raw = json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str).encode()
    return f'{prefix}:{hashlib.sha256(raw).hexdigest()}'


def strip_svg_prolog(svg):
    """Strip the XML prolog/DOCTYPE so the SVG can be inlined in HTML."""
    index = svg.find('<svg')
    return svg[index:] if index != -1 else svg


def render_dot_svg(dot, *, strip_prolog=False):
    """Render a ``graphviz.Digraph`` to an SVG string."""
    graphviz = _import_graphviz()
    try:
        svg = dot.pipe(format='svg').decode('utf-8')
    except (graphviz.ExecutableNotFound, subprocess.CalledProcessError) as exc:
        raise GraphRenderingUnavailable(
            'Graphviz "dot" executable is not available or failed to render.'
        ) from exc
    return strip_svg_prolog(svg) if strip_prolog else svg


def render_dot_png(dot, *, dpi=150):
    """Render a ``graphviz.Digraph`` to PNG bytes (export/download only)."""
    graphviz = _import_graphviz()
    if not 48 <= dpi <= 300:
        raise ValueError('dpi must be between 48 and 300')
    dot.attr(dpi=str(dpi))
    try:
        return dot.pipe(format='png')
    except (graphviz.ExecutableNotFound, subprocess.CalledProcessError) as exc:
        raise GraphRenderingUnavailable(
            'Graphviz "dot" executable is not available or failed to render.'
        ) from exc


def build_forest_dot(
    roots,
    *,
    children_fn,
    label_fn,
    url_fn=None,
    style_fn=None,
    edge_fn=None,
    synthetic_root_label=None,
    max_depth=DEFAULT_MAX_DEPTH,
    max_nodes=DEFAULT_MAX_NODES,
):
    """Build a ``Digraph`` for a forest of trees.

    ``style_fn(node, depth, is_leaf)`` may return extra DOT attributes
    (e.g. ``fillcolor``, ``shape`` or ``class``). ``edge_fn(parent,
    child, depth)`` may return extra edge attributes. Traversal is
    protected against cycles and bounded by ``max_depth``/``max_nodes``;
    cut-off branches get a single ``…`` placeholder node.
    """
    graphviz = _import_graphviz()
    dot = graphviz.Digraph(format='svg')
    dot.attr(rankdir='TB', nodesep='0.35', ranksep='0.55', splines='true')
    dot.attr('node', fontname='sans-serif', fontsize='11', ordering='out')
    dot.attr('edge', color=DEFAULT_EDGE_COLOR, arrowsize='0.7')

    visited = set()
    counter = [0]

    def add_placeholder(parent_id):
        placeholder_id = f'{parent_id}__truncated_{counter[0]}'
        if placeholder_id in visited:
            return
        visited.add(placeholder_id)
        dot.node(
            placeholder_id,
            label=TRUNCATED_LABEL,
            shape='box',
            style='dotted,rounded',
            color=DEFAULT_EDGE_COLOR,
            fontcolor=DEFAULT_EDGE_COLOR,
        )
        dot.edge(parent_id, placeholder_id, style='dotted')

    def visit(node, depth, *, is_root=False):
        current_id = node_id(node)
        if current_id in visited:
            return
        visited.add(current_id)
        counter[0] += 1

        children = list(children_fn(node))
        at_depth_limit = depth >= max_depth
        is_leaf = not children or at_depth_limit

        attrs = {}
        if style_fn is not None:
            attrs.update(style_fn(node, depth, is_leaf))
        else:
            attrs.update(default_node_style(depth, is_leaf=is_leaf, is_root=is_root))
        attrs.setdefault('ordering', 'out')
        attrs.setdefault('label', str(label_fn(node)))
        if url_fn is not None:
            url = url_fn(node)
            if url:
                attrs.setdefault('URL', str(url))
        dot.node(current_id, **attrs)

        if at_depth_limit:
            if children:
                add_placeholder(current_id)
            return

        for child in children:
            child_id = node_id(child)
            if counter[0] >= max_nodes:
                add_placeholder(current_id)
                break
            edge_attrs = dict(edge_fn(node, child, depth)) if edge_fn else {}
            dot.edge(current_id, child_id, **edge_attrs)
            visit(child, depth + 1)

    roots = list(roots)
    if synthetic_root_label is not None:
        root_id = '__root__'
        visited.add(root_id)
        counter[0] += 1
        dot.node(
            root_id,
            label=str(synthetic_root_label),
            ordering='out',
            **default_node_style(-1, is_root=True),
        )
        child_depth = 1
        for root in roots:
            if counter[0] >= max_nodes:
                add_placeholder(root_id)
                break
            dot.edge(root_id, node_id(root))
            visit(root, child_depth)
    else:
        single_root = len(roots) == 1
        for root in roots:
            visit(root, 0, is_root=single_root)

    return dot


def build_tree_dot(root, **kwargs):
    """Build a ``Digraph`` for a single rooted tree."""
    return build_forest_dot([root], **kwargs)


def render_tree_svg(*args, strip_prolog=False, **kwargs):
    """Build a forest/tree graph and render it to an SVG string."""
    return render_dot_svg(build_forest_dot(*args, **kwargs), strip_prolog=strip_prolog)


def render_single_tree_svg(root, *, strip_prolog=False, **kwargs):
    """Build a single rooted tree and render it to an SVG string."""
    return render_dot_svg(build_tree_dot(root, **kwargs), strip_prolog=strip_prolog)
