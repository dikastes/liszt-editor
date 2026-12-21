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
        url = reverse('dmont:genre_tree')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '<svg', html=False)
        self.assertContains(response, 'Sinfonie')
        self.assertContains(response, 'Sinfonie Nr. 1')
        update_url = reverse('dmont:genre_update', kwargs={'pk': self.child.pk})
        self.assertContains(response, f'href="{update_url}"')

    def test_genre_tree_svg_endpoint(self):
        url = reverse('dmont:genre_tree_svg')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.headers['Content-Type'].startswith('image/svg+xml'))
        self.assertIn(b'<svg', response.content)
        self.assertIn(b'Sinfonie', response.content)

    def test_instrument_tree_svg_endpoint(self):
        url = reverse('dmont:instrument_tree_svg')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Violine', response.content)

    def test_svg_response_is_gzipped_when_requested(self):
        url = reverse('dmont:genre_tree_svg')
        response = self.client.get(url, HTTP_ACCEPT_ENCODING='gzip')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers.get('Content-Encoding'), 'gzip')

    def test_all_tree_entities_have_svg_endpoints(self):
        for entity in (
            'genre',
            'instrument',
            'medium_of_performance',
            'medium_of_performance_instrument',
        ):
            response = self.client.get(reverse(f'dmont:{entity}_tree_svg'))
            self.assertEqual(response.status_code, 200, entity)
            self.assertIn(b'<svg', response.content)

    def test_genre_tree_png_endpoint(self):
        url = reverse('dmont:genre_tree_png')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers['Content-Type'], 'image/png')
        self.assertTrue(response.content.startswith(b'\x89PNG'))
        self.assertIn('attachment', response.headers['Content-Disposition'])

    def test_views_return_404_when_graphviz_unavailable(self):
        with mock.patch('dmont.views.graph.graphviz_available', return_value=False):
            response = self.client.get(reverse('dmont:genre_tree_svg'))
        self.assertEqual(response.status_code, 404)

    def test_unknown_entity_returns_404(self):
        from django.http import Http404

        from ..views.graph import get_entity_config

        with self.assertRaises(Http404):
            get_entity_config('work')

    def test_empty_forest_still_renders_synthetic_root(self):
        Genre.objects.all().delete()
        cache.clear()
        response = self.client.get(reverse('dmont:genre_tree_svg'))
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'<svg', response.content)
