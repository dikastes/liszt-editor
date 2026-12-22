from unittest import mock, skipUnless

from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse
from liszt_util.graphing import graphviz_available

from ..models import Genre, Instrument


@skipUnless(graphviz_available(), 'graphviz/dot not installed')
class DmontGraphTest(TestCase):
    def setUp(self):
        cache.clear()
        self.root = Genre.objects.create(genre_name='Sinfonie')
        self.child = Genre.objects.create(
            genre_name='Sinfonie Nr. 1',
            parent=self.root,
        )
        self.instrument = Instrument.objects.create(name='Violine')

    def test_genre_tree_page_renders_clickable_inline_svg(self):
        url = f'{reverse("dmont:genre_tree")}?root={self.root.pk}'
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '<svg', html=False)
        self.assertContains(response, 'Sinfonie')
        self.assertContains(response, 'Sinfonie Nr. 1')
        update_url = reverse('dmont:genre_update', kwargs={'pk': self.child.pk})
        self.assertContains(response, f'href="{update_url}"')

    def test_tree_toggle_is_single_button_in_right_sidebar(self):
        # List page: a single "Baum" toggle to this entity's tree view,
        # no menu with links to other entities' trees.
        response = self.client.get(reverse('dmont:genre_list'))
        self.assertEqual(response.status_code, 200)
        tree_url = reverse('dmont:genre_tree')
        self.assertContains(response, f'href="{tree_url}"')
        self.assertContains(response, 'Baum')
        for entity in ('instrument', 'medium_of_performance'):
            other_tree_url = reverse(f'dmont:{entity}_tree')
            self.assertNotContains(response, f'href="{other_tree_url}"')

        # Tree page: the same toggle now reads "Liste" and links back
        # to the list; it is rendered in the right-hand nav block, i.e.
        # after the main content in the DOM.
        response = self.client.get(reverse('dmont:genre_tree'))
        self.assertEqual(response.status_code, 200)
        list_url = reverse('dmont:genre_list')
        self.assertContains(response, 'Liste')
        content = response.content
        self.assertGreater(
            content.rindex(f'href="{list_url}"'.encode()),
            content.index(b'tree-graph'),
        )

    def test_tree_page_has_root_subheading_without_page_title_or_downloads(self):
        url = f'{reverse("dmont:genre_tree")}?root={self.root.pk}'
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, '<h1', html=False)
        self.assertContains(
            response,
            '<h2 class="mb-5">Sinfonie</h2>',
            html=False,
        )
        self.assertNotContains(response, 'Klicken Sie auf einen Knoten')
        self.assertNotContains(response, 'graph.svg')
        self.assertNotContains(response, 'graph.png')

    def test_node_boxes_are_clickable_across_full_area(self):
        url = f'{reverse("dmont:genre_tree")}?root={self.root.pk}'
        response = self.client.get(url)
        self.assertContains(response, 'pointer-events: all')

    def test_graph_download_paths_return_404(self):
        for suffix in ('graph.svg', 'graph.png'):
            response = self.client.get(f'/dmont/genres/{suffix}')
            self.assertEqual(response.status_code, 404, suffix)

    def test_tree_page_has_counts_and_root_sections(self):
        response = self.client.get(reverse('dmont:genre_tree'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['genre_count'], Genre.objects.count())
        self.assertGreater(response.context['genre_count'], 0)
        # By default only the first root's partial graph is rendered.
        sections = response.context['tree_sections']
        self.assertEqual(len(sections), 1)
        self.assertEqual(
            response.context['selected_root'],
            response.context['tree_roots'][0],
        )
        self.assertContains(response, f'href="?root={self.root.pk}"', html=False)

    def test_tree_page_renders_only_children_of_selected_root(self):
        url = f'{reverse("dmont:genre_tree")}?root={self.root.pk}'
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['selected_root'].pk, self.root.pk)

        sections = response.context['tree_sections']
        self.assertEqual(len(sections), 1)
        svg = sections[0]['svg']
        self.assertIn('Sinfonie Nr. 1', svg)
        # The selected root itself is not rendered as a graph node.
        self.assertNotIn('<title>Sinfonie</title>', svg)

    def test_tree_page_unknown_root_returns_404(self):
        for param in ('999999', 'abc'):
            response = self.client.get(f'{reverse("dmont:genre_tree")}?root={param}')
            self.assertEqual(response.status_code, 404, param)

    def test_tree_page_leaf_root_has_no_subtrees(self):
        url = f'{reverse("dmont:genre_tree")}?root={self.child.pk}'
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['tree_sections'][0]['svg'], '')
        self.assertContains(response, 'Keine Teilbäume')

    def test_medium_of_performance_tree_is_disabled(self):
        from django.http import Http404

        from ..views.graph import get_entity_config

        with self.assertRaises(Http404):
            get_entity_config('medium_of_performance')
        for suffix in ('graph', 'graph.svg', 'graph.png'):
            response = self.client.get(f'/dmont/medium_of_performances/{suffix}')
            self.assertEqual(response.status_code, 404, suffix)
        list_response = self.client.get(reverse('dmont:medium_of_performance_list'))
        self.assertNotContains(list_response, 'Baum')

    def test_medium_of_performance_instrument_tree_is_disabled(self):
        from django.http import Http404

        from ..views.graph import get_entity_config

        with self.assertRaises(Http404):
            get_entity_config('medium_of_performance_instrument')
        for suffix in ('graph', 'graph.svg', 'graph.png'):
            response = self.client.get(f'/dmont/medium_of_performance_instruments/{suffix}')
            self.assertEqual(response.status_code, 404, suffix)

    def test_views_return_404_when_graphviz_unavailable(self):
        with mock.patch('dmont.views.graph.graphviz_available', return_value=False):
            response = self.client.get(reverse('dmont:genre_tree'))
        self.assertEqual(response.status_code, 404)

    def test_unknown_entity_returns_404(self):
        from django.http import Http404

        from ..views.graph import get_entity_config

        with self.assertRaises(Http404):
            get_entity_config('work')

    def test_empty_forest_still_renders_synthetic_root(self):
        Genre.objects.all().delete()
        cache.clear()
        response = self.client.get(reverse('dmont:genre_tree'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '<svg', html=False)
