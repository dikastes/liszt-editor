from datetime import date
from unittest.mock import patch

from django.test import SimpleTestCase, TestCase

from slub_pylobid.pylobid import GNDAPIError

from ..models import Corporation, Person, Place, Period, SubjectTerm, Work, max_trials


class LobidSearchTest(SimpleTestCase):

    @patch('dmad_on_django.models.person.requests.get')
    def test_person_search_returns_json_and_builds_url(self, mock_get):
        mock_get.return_value.json.return_value = [{'id': '1'}]

        result = Person.search('Liszt')

        self.assertEqual(result, [{'id': '1'}])
        self.assertIn('filter=(type:Person)', mock_get.call_args.args[0])
        self.assertIn('q=Liszt', mock_get.call_args.args[0])

    @patch('dmad_on_django.models.corporation.requests.get')
    def test_corporation_search_returns_json(self, mock_get):
        mock_get.return_value.json.return_value = [{'id': '2'}]

        self.assertEqual(Corporation.search('Breitkopf'), [{'id': '2'}])
        self.assertIn('type:Company OR type:CorporateBody', mock_get.call_args.args[0])

    @patch('dmad_on_django.models.place.requests.get')
    def test_place_search_returns_json(self, mock_get):
        mock_get.return_value.json.return_value = [{'id': '3'}]

        self.assertEqual(Place.search('Weimar'), [{'id': '3'}])
        self.assertIn('type:PlaceOrGeographicName', mock_get.call_args.args[0])

    @patch('dmad_on_django.models.subjectterm.requests.get')
    def test_subject_term_search_returns_json(self, mock_get):
        mock_get.return_value.json.return_value = [{'id': '4'}]

        self.assertEqual(SubjectTerm.search('Klavier'), [{'id': '4'}])
        self.assertIn('type:SubjectHeading', mock_get.call_args.args[0])

    @patch('dmad_on_django.models.work.requests.get')
    def test_work_search_returns_json(self, mock_get):
        mock_get.return_value.json.return_value = [{'id': '5'}]

        self.assertEqual(Work.search('Sonate'), [{'id': '5'}])
        self.assertIn('type:Work', mock_get.call_args.args[0])


class LobidFetchTest(SimpleTestCase):

    @patch('dmad_on_django.models.person.PyLobidPerson')
    def test_person_fetch_raw_stores_entity_dict_from_mocked_api(self, mock_client):
        mock_client.return_value.ent_dict = {'preferredName': 'Liszt, Franz'}

        person = Person(gnd_id='118559263')
        person.fetch_raw()

        mock_client.assert_called_once_with(
            'http://d-nb.info/gnd/118559263',
            fetch_related=False,
        )
        self.assertIn('Liszt, Franz', person.raw_data)

    @patch('dmad_on_django.models.corporation.PyLobidOrg')
    def test_corporation_fetch_raw_stores_entity_dict_from_mocked_api(self, mock_client):
        mock_client.return_value.ent_dict = {'preferredName': 'Breitkopf & Härtel'}

        corporation = Corporation(gnd_id='2006459-8')
        corporation.fetch_raw()

        mock_client.assert_called_once_with(
            'http://d-nb.info/gnd/2006459-8',
            fetch_related=False,
        )
        self.assertIn('Breitkopf', corporation.raw_data)

    @patch('dmad_on_django.models.subjectterm.PyLobidClient')
    def test_subject_term_fetch_raw_stores_entity_dict_from_mocked_api(self, mock_client):
        mock_client.return_value.ent_dict = {'preferredName': 'Klavier'}

        subject_term = SubjectTerm(gnd_id='4030982-4')
        subject_term.fetch_raw()

        mock_client.assert_called_once_with(
            'http://d-nb.info/gnd/4030982-4',
            fetch_related=False,
        )
        self.assertIn('Klavier', subject_term.raw_data)

    @patch('dmad_on_django.models.subjectterm.PyLobidClient')
    def test_subject_term_fetch_raw_raises_api_error_after_retries(self, mock_client):
        mock_client.side_effect = GNDAPIError('GND API error code: 500')

        subject_term = SubjectTerm(gnd_id='4558162-9')

        with self.assertRaises(GNDAPIError):
            subject_term.fetch_raw()
        self.assertEqual(mock_client.call_count, max_trials)

    @patch('dmad_on_django.models.work.PyLobidWork')
    def test_work_fetch_raw_stores_entity_dict_from_mocked_api(self, mock_client):
        mock_client.return_value.ent_dict = {'preferredName': 'Sonate h-Moll'}

        work = Work(gnd_id='300000001')
        work.fetch_raw()

        mock_client.assert_called_once_with(
            'http://d-nb.info/gnd/300000001',
            fetch_related=False,
        )
        self.assertIn('Sonate h-Moll', work.raw_data)


class PersonMappingTest(SimpleTestCase):

    def test_map_gender(self):
        self.assertEqual(
            Person.map_gender('https://d-nb.info/standards/vocab/gnd/gender#male'),
            Person.Gender.MALE,
        )
        self.assertEqual(
            Person.map_gender('https://d-nb.info/standards/vocab/gnd/gender#female'),
            Person.Gender.FEMALE,
        )
        self.assertEqual(Person.map_gender(None), Person.Gender.NULL)

    def test_map_date_fills_missing_parts(self):
        self.assertEqual(Person.map_date('1811'), '1811-1-1')
        self.assertEqual(Person.map_date('1811-10'), '1811-10-1')
        self.assertEqual(Person.map_date('1811-10-22'), '1811-10-22')
        self.assertEqual(Person.map_date('1811-??-??'), '1811-1-1')

    def test_map_date_returns_none_without_year(self):
        self.assertIsNone(Person.map_date('unknown'))

    def test_map_date_rejects_too_many_parts(self):
        with self.assertRaises(Exception):
            Person.map_date('1811-10-22-extra')


class PeriodJsonImportTest(TestCase):

    def test_parse_date_with_fallback(self):
        self.assertEqual(
            Period.parse_date_with_fallback('22.10.1811'),
            date(1811, 10, 22),
        )
        self.assertEqual(
            Period.parse_date_with_fallback('1811'),
            date(1811, 1, 1),
        )
        self.assertEqual(
            Period.parse_date_with_fallback('1811', fallback_month=6, fallback_day=15),
            date(1811, 6, 15),
        )
        self.assertIsNone(Period.parse_date_with_fallback('unknown'))

    def test_create_single_period_from_json_uses_earliest_and_latest_dates(self):
        period = Period.create_single_period_from_json({
            'dateOfEstablishment': ['1811', '22.10.1811'],
            'dateOfTermination': ['1886', '1885'],
        })

        self.assertEqual(period.not_before, date(1811, 1, 1))
        self.assertEqual(period.not_after, date(1886, 1, 1))
        self.assertIn('01.01.1811', period.display)
        self.assertIn('01.01.1886', period.display)

    def test_create_single_period_from_json_without_dates(self):
        period = Period.create_single_period_from_json({})

        self.assertIsNone(period.not_before)
        self.assertIsNone(period.not_after)
        self.assertEqual(period.display, 'unbekannter Zeitraum')
