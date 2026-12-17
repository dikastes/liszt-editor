from datetime import datetime, UTC
from unittest.mock import patch

from django.test import SimpleTestCase, TestCase

from ..models import ZotItem
from ..tasks import update_zotero_items
from ..zot_utils import create_zotitem, items_to_dict


def zotero_item(key='ABC123', version='7'):
    return {
        'data': {
            'key': key,
            'creators': [{'creatorType': 'author', 'firstName': 'Franz', 'lastName': 'Liszt'}],
            'date': '1850',
            'itemType': 'book',
            'title': 'Title',
            'shortTitle': 'Short',
            'publicationTitle': 'Publication',
            'dateModified': '2024-01-02T03:04:05Z',
            'pages': '12',
            'version': version,
        },
        'links': {
            'alternate': {'href': f'https://zotero.org/alternate/{key}'},
            'self': {'href': f'https://api.zotero.org/self/{key}'},
        },
    }


def bib_dict(key='ABC123', version='7'):
    return {
        'key': key,
        'creators': "[{'creatorType': 'author', 'firstName': 'Franz', 'lastName': 'Liszt'}]",
        'date': '1850',
        'itemType': 'book',
        'title': 'Title',
        'shortTitle': 'Short',
        'publicationTitle': 'Publication',
        'dateModified': '2024-01-02 03:04:05+00:00',
        'pages': '12',
        'version': version,
        'zot_html_link': f'https://zotero.org/alternate/{key}',
        'zot_api_link': f'https://api.zotero.org/self/{key}',
    }


class ItemsToDictTest(SimpleTestCase):

    @patch('bib.zot_utils.zotero.Zotero')
    def test_fetches_top_items_and_maps_all_fields(self, mock_zotero):
        client = mock_zotero.return_value
        client.top.return_value = [zotero_item()]

        result = items_to_dict('library', 'group', 'secret', limit=5, start=0)

        mock_zotero.assert_called_once_with('library', 'group', 'secret')
        client.top.assert_called_once_with(limit=5, start=0)
        self.assertIsNone(result['error'])
        self.assertEqual(len(result['items']), 1)
        self.assertEqual(result['bibs'], [{
            'key': 'ABC123',
            'creators': "[{'creatorType': 'author', 'firstName': 'Franz', 'lastName': 'Liszt'}]",
            'date': '1850',
            'itemType': 'book',
            'title': 'Title',
            'shortTitle': 'Short',
            'publicationTitle': 'Publication',
            'dateModified': '2024-01-02T03:04:05Z',
            'pages': '12',
            'version': '7',
            'zot_html_link': 'https://zotero.org/alternate/ABC123',
            'zot_api_link': 'https://api.zotero.org/self/ABC123',
        }])

    @patch('bib.zot_utils.zotero.Zotero')
    def test_since_version_uses_everything_top_query(self, mock_zotero):
        client = mock_zotero.return_value
        client.top.return_value = [zotero_item()]
        client.everything.return_value = [zotero_item()]

        result = items_to_dict(
            'library', 'group', 'secret', limit=5, since_version=4
        )

        client.top.assert_called_once_with(since=4)
        client.everything.assert_called_once_with(client.top.return_value)
        self.assertEqual(len(result['bibs']), 1)

    @patch('bib.zot_utils.zotero.Zotero')
    def test_without_limit_fetches_all_top_items(self, mock_zotero):
        client = mock_zotero.return_value
        client.top.return_value = []
        client.everything.return_value = []

        result = items_to_dict('library', 'group', 'secret', limit=None)

        client.top.assert_called_once_with()
        client.everything.assert_called_once_with(client.top.return_value)
        self.assertEqual(result['bibs'], [])
        self.assertIsNone(result['error'])

    @patch('bib.zot_utils.zotero.Zotero')
    def test_api_error_is_returned_as_error_and_no_bibs(self, mock_zotero):
        client = mock_zotero.return_value
        client.top.side_effect = RuntimeError('zotero unavailable')

        result = items_to_dict('library', 'group', 'secret', limit=5)

        self.assertEqual(result['error'], 'zotero unavailable')
        self.assertIsNone(result['items'])
        self.assertEqual(result['bibs'], [])


class CreateZotItemTest(TestCase):

    def test_creates_item_from_bib_dict(self):
        item = create_zotitem(bib_dict())
        item.refresh_from_db()

        self.assertEqual(item.zot_key, 'ABC123')
        self.assertEqual(item.zot_creator, bib_dict()['creators'])
        self.assertEqual(item.zot_title, 'Title')
        self.assertEqual(item.zot_short_title, 'Short')
        self.assertEqual(item.zot_pub_title, 'Publication')
        self.assertEqual(item.date_modified, datetime(2024, 1,2, 3, 4, 5, tzinfo=UTC))
        self.assertEqual(item.zot_version, 7)
        self.assertEqual(item.zot_html_link, 'https://zotero.org/alternate/ABC123')
        self.assertEqual(item.zot_api_link, 'https://api.zotero.org/self/ABC123')

    def test_updates_existing_item(self):
        ZotItem.objects.create(zot_key='ABC123', zot_title='Old')

        item = create_zotitem(bib_dict(version='9'))
        item.refresh_from_db()

        self.assertEqual(ZotItem.objects.count(), 1)
        self.assertEqual(item.pk, 'ABC123')
        self.assertEqual(item.zot_title, 'Title')
        self.assertEqual(item.zot_version, 9)


class UpdateZoteroItemsTaskTest(TestCase):

    @patch('bib.tasks.items_to_dict')
    def test_updates_items_and_returns_created_count(self, mock_items_to_dict):
        mock_items_to_dict.return_value = {
            'items': [zotero_item()],
            'error': None,
            'bibs': [bib_dict()],
        }

        count = update_zotero_items()

        self.assertEqual(count, 1)
        self.assertTrue(ZotItem.objects.filter(zot_key='ABC123').exists())
        mock_items_to_dict.assert_called_once()
        self.assertIsNone(mock_items_to_dict.call_args.kwargs['since_version'])

    @patch('bib.tasks.items_to_dict')
    def test_uses_since_version_of_first_item(self, mock_items_to_dict):
        ZotItem.objects.create(zot_key='OLD', zot_version=12)
        mock_items_to_dict.return_value = {
            'items': [],
            'error': None,
            'bibs': [],
        }

        count = update_zotero_items()

        self.assertEqual(count, 0)
        self.assertEqual(
            mock_items_to_dict.call_args.kwargs['since_version'],
            12,
        )
