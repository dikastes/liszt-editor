from unittest.mock import MagicMock, patch

import requests
from django.test import SimpleTestCase

from ..rism_tools import get_rism_data


class RismToolsTest(SimpleTestCase):

    @patch('dmrism.rism_tools.parse_xml_to_array')
    @patch('dmrism.rism_tools.requests.get')
    def test_successful_fetch_sends_token_and_parses_first_record(
        self, mock_get, mock_parse
    ):
        response = MagicMock()
        response.status_code = 200
        response.content = b'<xml />'
        mock_get.return_value = response
        record = MagicMock(name='record')
        mock_parse.return_value = [record, MagicMock(name='second')]

        result = get_rism_data('123456')

        self.assertIs(result, record)
        self.assertEqual(
            mock_get.call_args.args[0],
            'https://muscat.rism.info/data/sources/123456',
        )
        self.assertIn('Authorization', mock_get.call_args.kwargs['headers'])
        mock_parse.assert_called_once()

    @patch('dmrism.rism_tools.requests.get')
    def test_unauthorized_raises_readable_error(self, mock_get):
        response = MagicMock(status_code=401)
        mock_get.return_value = response

        with self.assertRaisesMessage(Exception, 'Ungültiger RISM API-Token'):
            get_rism_data('123456')

    @patch('dmrism.rism_tools.requests.get')
    def test_not_found_raises_readable_error(self, mock_get):
        response = MagicMock(status_code=404)
        mock_get.return_value = response

        with self.assertRaisesMessage(Exception, 'Ungültige RISM-ID: 123456'):
            get_rism_data('123456')

    @patch('dmrism.rism_tools.requests.get', side_effect=requests.exceptions.Timeout())
    def test_timeout_raises_readable_error(self, mock_get):
        with self.assertRaisesMessage(Exception, 'Netzwerkfehler'):
            get_rism_data('123456')
