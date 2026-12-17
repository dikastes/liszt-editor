from unittest.mock import MagicMock

from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from ..forms.manifestation import ManifestationSearchForm


class ManifestationSearchFormTest(SimpleTestCase):

    def test_invalid_form_returns_empty_query_set(self):
        searchqueryset = MagicMock()
        form = ManifestationSearchForm(
            {'q': 'x', 'unexpected': 'y'},
            searchqueryset=searchqueryset,
        )

        with self.settings(HAYSTACK_CONNECTIONS={
            'default': {'ENGINE': 'haystack.backends.simple_backend.SimpleEngine'},
        }):
            result = form.search()

        self.assertEqual(list(result), [])

    def test_empty_query_returns_unfiltered_query_set(self):
        searchqueryset = MagicMock()
        form = ManifestationSearchForm({'q': ''}, searchqueryset=searchqueryset)

        result = form.search()

        self.assertIs(result, searchqueryset)
        searchqueryset.filter.assert_not_called()

    def test_numeric_query_above_99_searches_signature_and_plate_number(self):
        searchqueryset = MagicMock()
        form = ManifestationSearchForm({'q': '123'}, searchqueryset=searchqueryset)

        result = form.search()

        self.assertIs(result, searchqueryset.filter.return_value)
        searchqueryset.filter.assert_called_once()

    def test_alphanumeric_query_is_normalized_for_signature_search(self):
        searchqueryset = MagicMock()
        form = ManifestationSearchForm({'q': 'A-12 3'}, searchqueryset=searchqueryset)

        result = form.search()

        self.assertIs(result, searchqueryset.filter.return_value)
        searchqueryset.filter.assert_called_once()

    def test_search_form_has_expected_placeholder_classes(self):
        form = ManifestationSearchForm()

        self.assertEqual(form.fields['q'].widget.attrs['id'], 'query')
        self.assertIn('input', form.fields['q'].widget.attrs['class'])


class SearchViewRedirectTest(TestCase):

    def test_empty_search_redirects_to_list_view(self):
        response = self.client.get(reverse('edwoca:expression_search'))

        self.assertRedirects(response, reverse('edwoca:expression_list'))
