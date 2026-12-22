from importlib import import_module
from types import SimpleNamespace
from unittest import mock

from django.apps import apps as django_apps
from django.test import SimpleTestCase, TestCase
from dmad_on_django.models import SubjectTerm, SubjectTermName

from ..models import Genre, Instrument

migration = import_module('dmont.migrations.0007_import_mvdb_taxonomies')


class MvdbImportMigrationTest(TestCase):
    def test_imports_all_genres_and_instruments(self):
        self.assertEqual(Genre.objects.count(), 236)
        self.assertEqual(Instrument.objects.count(), 99)

    def test_genre_parent_relationships(self):
        sinfonie = Genre.objects.get(genre_name='Sinfonie')
        self.assertEqual(sinfonie.parent.genre_name, 'Orchestermusik')

        roots = Genre.objects.filter(parent__isnull=True)
        self.assertEqual(
            set(roots.values_list('genre_name', flat=True)),
            {'Vokalmusik', 'Instrumentalmusik'},
        )

    def test_genre_with_multiple_parents_keeps_first_parent(self):
        romanze = Genre.objects.get(genre_name='Romanze')
        self.assertEqual(romanze.parent.genre_name, 'Vokalmusik')

    def test_instrument_parent_and_abbreviation(self):
        violin = Instrument.objects.get(name='Violine')
        self.assertEqual(violin.abbreviation, 'vl')
        self.assertEqual(violin.parent.name, 'Streichinstrument')

    def test_duplicate_instrument_names_are_kept_per_gnd_id(self):
        baritons = Instrument.objects.filter(name='Bariton')
        self.assertEqual(baritons.count(), 2)
        self.assertEqual(
            set(baritons.values_list('parent__name', flat=True)),
            {'Blechblasinstrument', 'Stimme'},
        )

    def test_duplicate_shorthand_is_only_assigned_once(self):
        # Both Bügelhorn and Horn use "hrn" in the source table, but
        # Instrument.abbreviation is unique; Bügelhorn appears first.
        self.assertEqual(
            Instrument.objects.get(name='Bügelhorn').abbreviation,
            'hrn',
        )
        self.assertIsNone(Instrument.objects.get(name='Horn').abbreviation)

    @mock.patch('dmad_on_django.models.SubjectTerm.fetch_or_get')
    def test_import_links_dmad_subject_terms(self, fetch_or_get):
        def fake_fetch(gnd_id):
            term, _created = SubjectTerm.objects.get_or_create(gnd_id=gnd_id)
            SubjectTermName.objects.get_or_create(subject_term=term, name=gnd_id, status='P')
            return term

        fetch_or_get.side_effect = fake_fetch
        editor = SimpleNamespace(
            connection=SimpleNamespace(
                alias='default',
                settings_dict={'NAME': 'data/db.sqlite3'},
            )
        )

        migration._import_taxonomy(
            django_apps,
            editor,
            filename='mvdb_instruments.csv',
            model_name='Instrument',
            name_field='name',
            include_abbreviation=True,
            dmad_field='dmad_instrument',
            subject_term_cache={},
        )

        violin = Instrument.objects.filter(name='Violine', dmad_instrument__isnull=False).first()
        self.assertIsNotNone(violin)
        self.assertEqual(violin.dmad_instrument.gnd_id, '4019791-8')
        self.assertTrue(fetch_or_get.called)


def _fake_editor(db_name):
    return SimpleNamespace(connection=SimpleNamespace(settings_dict={'NAME': db_name}))


def _mock_subject_term(pk=123, *, has_primary_name=True):
    term = mock.MagicMock(pk=pk)
    term.names.filter.return_value.exists.return_value = has_primary_name
    return term


class FetchSubjectTermTest(SimpleTestCase):
    @mock.patch('dmad_on_django.models.SubjectTerm.fetch_or_get')
    def test_fetch_triggers_dmad_import_and_caches_result(self, fetch_or_get):
        term = _mock_subject_term()
        fetch_or_get.return_value = term
        cache = {}

        result = migration._fetch_subject_term(
            '4019791-8',
            schema_editor=_fake_editor('data/db.sqlite3'),
            cache=cache,
        )

        self.assertIs(result, term)
        fetch_or_get.assert_called_once_with('4019791-8')

        # Second call uses the cache instead of fetching again.
        again = migration._fetch_subject_term(
            '4019791-8',
            schema_editor=_fake_editor('data/db.sqlite3'),
            cache=cache,
        )
        self.assertIs(again, term)
        fetch_or_get.assert_called_once_with('4019791-8')

    @mock.patch('dmad_on_django.models.SubjectTerm.fetch_or_get')
    def test_fetch_failure_returns_none_and_is_cached(self, fetch_or_get):
        fetch_or_get.side_effect = RuntimeError('network down')
        cache = {}

        with self.assertLogs('dmont.migrations.0007_import_mvdb_taxonomies', level='WARNING'):
            result = migration._fetch_subject_term(
                '4019791-8',
                schema_editor=_fake_editor('data/db.sqlite3'),
                cache=cache,
            )
            again = migration._fetch_subject_term(
                '4019791-8',
                schema_editor=_fake_editor('data/db.sqlite3'),
                cache=cache,
            )

        self.assertIsNone(result)
        self.assertIsNone(again)
        fetch_or_get.assert_called_once_with('4019791-8')

    @mock.patch('dmad_on_django.models.SubjectTerm.fetch_or_get')
    def test_term_without_primary_name_is_not_linked(self, fetch_or_get):
        fetch_or_get.return_value = _mock_subject_term(has_primary_name=False)

        result = migration._fetch_subject_term(
            '4019791-8',
            schema_editor=_fake_editor('data/db.sqlite3'),
            cache={},
        )

        self.assertIsNone(result)

    @mock.patch('dmad_on_django.models.SubjectTerm.fetch_or_get')
    def test_no_network_fetch_on_ephemeral_test_database(self, fetch_or_get):
        result = migration._fetch_subject_term(
            '4019791-8',
            schema_editor=_fake_editor('file:memorydb_default?mode=memory&cache=shared'),
            cache={},
        )

        self.assertIsNone(result)
        fetch_or_get.assert_not_called()
