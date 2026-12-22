from dataclasses import dataclass, field
from unittest import mock, skipUnless

from django.test import SimpleTestCase
from liszt_util.graphing import (
    build_forest_dot,
    build_tree_dot,
    graphviz_available,
    make_graph_cache_key,
    render_dot_svg,
    strip_svg_prolog,
)


@dataclass
class FakeNode:
    pk: int
    label: str
    children: list = field(default_factory=list)


def fake_children(node):
    return node.children


class GraphvizAvailabilityTest(SimpleTestCase):
    def tearDown(self):
        graphviz_available.cache_clear()

    @mock.patch('liszt_util.graphing.shutil.which', return_value=None)
    def test_unavailable_without_dot_binary(self, _which):
        graphviz_available.cache_clear()
        self.assertFalse(graphviz_available())


@skipUnless(graphviz_available(), 'graphviz/dot not installed')
class GraphingTest(SimpleTestCase):
    def test_strip_svg_prolog(self):
        svg = '<?xml version="1.0"?>\n<svg></svg>'
        self.assertEqual(strip_svg_prolog(svg), '<svg></svg>')

    def test_make_graph_cache_key_changes_with_payload(self):
        self.assertEqual(
            make_graph_cache_key({'a': 1}),
            make_graph_cache_key({'a': 1}),
        )
        self.assertNotEqual(
            make_graph_cache_key({'a': 1}),
            make_graph_cache_key({'a': 2}),
        )

    def test_single_tree_renders_svg_with_root_and_children(self):
        child = FakeNode(2, 'Kind')
        root = FakeNode(1, 'Wurzel', [child])
        dot = build_tree_dot(
            root,
            children_fn=fake_children,
            label_fn=lambda node: node.label,
            url_fn=lambda node: f'/nodes/{node.pk}/',
        )
        source = dot.source
        self.assertIn('ordering=out', source)
        # Nodes are unfilled square boxes with black outlines/text,
        # edges are black as well.
        self.assertNotIn('fillcolor', source)
        self.assertNotIn('rounded', source)
        self.assertNotIn('filled', source)
        self.assertIn('color="#000000"', source)
        self.assertIn('fontcolor="#000000"', source)

        svg = render_dot_svg(dot)
        self.assertIn('<svg', svg)
        self.assertIn('Wurzel', svg)
        self.assertIn('Kind', svg)
        self.assertIn('href="/nodes/1/"', svg)
        self.assertIn('tree&#45;root', svg)

    def test_forest_uses_synthetic_root(self):
        first = FakeNode(1, 'Eins')
        second = FakeNode(2, 'Zwei')
        dot = build_forest_dot(
            [first, second],
            children_fn=fake_children,
            label_fn=lambda node: node.label,
            synthetic_root_label='Alle',
        )
        svg = render_dot_svg(dot, strip_prolog=True)
        self.assertTrue(svg.startswith('<svg'))
        self.assertIn('Alle', svg)
        self.assertIn('Eins', svg)
        self.assertIn('Zwei', svg)
        self.assertIn('tree&#45;root', svg)

    def test_cycle_does_not_recurse_forever(self):
        first = FakeNode(1, 'Eins')
        second = FakeNode(2, 'Zwei', [first])
        first.children = [second]
        dot = build_tree_dot(
            first,
            children_fn=fake_children,
            label_fn=lambda node: node.label,
        )
        svg = render_dot_svg(dot)
        self.assertIn('Eins', svg)
        self.assertIn('Zwei', svg)

    def test_max_depth_adds_placeholder(self):
        leaf = FakeNode(3, 'Blatt')
        middle = FakeNode(2, 'Mitte', [leaf])
        root = FakeNode(1, 'Wurzel', [middle])
        dot = build_tree_dot(
            root,
            children_fn=fake_children,
            label_fn=lambda node: node.label,
            max_depth=1,
        )
        svg = render_dot_svg(dot)
        self.assertIn('Mitte', svg)
        self.assertNotIn('Blatt', svg)
        self.assertIn('…', svg)
