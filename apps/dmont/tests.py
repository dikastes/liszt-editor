from django.apps import apps
from django.contrib import admin
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from dmad_on_django.models import Status, SubjectTerm, SubjectTermName
from dmad_on_django.registry import get_links

from .models import (
    Genre,
    Instrument,
    MediumOfPerformance,
    MediumOfPerformanceInstrument,
)
from .search_indexes import (
    GenreIndex,
    InstrumentIndex,
    MediumOfPerformanceIndex,
)


class DmontModelTest(TestCase):
    def setUp(self):
        self.subject_term = SubjectTerm.objects.create(interim_designator='string term')
        SubjectTermName.objects.create(
            name='string term',
            status=Status.PRIMARY,
            subject_term=self.subject_term,
        )

    def test_genre_is_only_registered_in_dmont(self):
        self.assertIs(apps.get_model('dmont', 'Genre'), Genre)
        with self.assertRaises(LookupError):
            apps.get_model('edwoca', 'Genre')

    def test_genre_references_dmad_subject_term(self):
        genre = Genre.objects.create(
            genre_name='sonata',
            definition='definition',
            dmad_genre=self.subject_term,
        )
        self.assertEqual(genre.dmad_genre, self.subject_term)
        self.assertEqual(genre.get_absolute_url(), reverse('dmont:genre_update', kwargs={'pk': genre.pk}))

    def test_instrument_has_name_definition_abbreviation_and_dmad_reference(self):
        instrument = Instrument.objects.create(
            name='Violine',
            definition='bowed string instrument',
            abbreviation='vl',
            dmad_instrument=self.subject_term,
        )
        self.assertEqual(str(instrument), 'Violine (vl)')
        self.assertEqual(instrument.dmad_instrument, self.subject_term)

    def test_instrument_abbreviation_is_unique(self):
        Instrument.objects.create(name='Violine', abbreviation='vl')
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Instrument.objects.create(name='Other', abbreviation='vl')

    def test_medium_of_performance_has_name_and_instruments_with_quantity(self):
        medium = MediumOfPerformance.objects.create(name='string orchestra')
        violin = Instrument.objects.create(name='Violine', abbreviation='vl')
        viola = Instrument.objects.create(name='Viola', abbreviation='va')
        MediumOfPerformanceInstrument.objects.create(
            medium_of_performance=medium,
            instrument=violin,
            quantity=12,
        )
        MediumOfPerformanceInstrument.objects.create(
            medium_of_performance=medium,
            instrument=viola,
            quantity=8,
        )
        self.assertEqual(medium.instruments.count(), 2)
        self.assertEqual(
            medium.instrument_assignments.get(instrument=violin).quantity,
            12,
        )

    def test_instrument_can_only_appear_once_per_medium_of_performance(self):
        medium = MediumOfPerformance.objects.create(name='ensemble')
        instrument = Instrument.objects.create(name='Flöte', abbreviation='fl')
        MediumOfPerformanceInstrument.objects.create(
            medium_of_performance=medium,
            instrument=instrument,
            quantity=2,
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                MediumOfPerformanceInstrument.objects.create(
                    medium_of_performance=medium,
                    instrument=instrument,
                    quantity=1,
                )

    def test_quantity_must_be_positive_at_database_level(self):
        medium = MediumOfPerformance.objects.create(name='ensemble')
        instrument = Instrument.objects.create(name='Oboe', abbreviation='ob')
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                MediumOfPerformanceInstrument.objects.create(
                    medium_of_performance=medium,
                    instrument=instrument,
                    quantity=0,
                )


class DmontViewTest(TestCase):
    def setUp(self):
        self.subject_term = SubjectTerm.objects.create(interim_designator='term')
        SubjectTermName.objects.create(
            name='term',
            status=Status.PRIMARY,
            subject_term=self.subject_term,
        )
        self.genre = Genre.objects.create(
            genre_name='symphony',
            dmad_genre=self.subject_term,
        )
        self.instrument = Instrument.objects.create(
            name='Violine',
            abbreviation='vl',
            dmad_instrument=self.subject_term,
        )
        self.medium = MediumOfPerformance.objects.create(name='orchestra')
        self.assignment = MediumOfPerformanceInstrument.objects.create(
            medium_of_performance=self.medium,
            instrument=self.instrument,
            quantity=24,
        )

    def test_models_are_registered_in_admin(self):
        for model in [
            Genre,
            Instrument,
            MediumOfPerformance,
            MediumOfPerformanceInstrument,
        ]:
            self.assertTrue(admin.site.is_registered(model))

    def test_list_and_search_views_exist_for_all_models(self):
        entities = [
            'genre',
            'instrument',
            'medium_of_performance',
            'medium_of_performance_instrument',
        ]
        for entity in entities:
            list_url = reverse(f'dmont:{entity}_list')
            search_url = reverse(f'dmont:{entity}_search')
            self.assertEqual(self.client.get(list_url).status_code, 200)
            self.assertRedirects(
                self.client.get(search_url),
                list_url,
            )

    def test_genre_create_and_detail_views(self):
        create_url = reverse('dmont:genre_create')
        create_page = self.client.get(create_url)
        self.assertContains(create_page, 'id_dmad_genre')
        self.assertContains(create_page, '<input type="hidden" name="dmad_genre"')
        self.assertNotContains(create_page, '<select name="dmad_genre"')
        self.assertContains(
            create_page,
            reverse('dmont:subject_term_search'),
        )
        self.assertNotContains(create_page, '<ul class="menu">')

        response = self.client.post(create_url, {
            'genre_name': 'concerto',
            'definition': 'definition',
            'dmad_genre': self.subject_term.pk,
        })
        genre = Genre.objects.get(genre_name='concerto')
        self.assertRedirects(
            response,
            reverse('dmont:genre_update', kwargs={'pk': genre.pk}),
        )

        detail_response = self.client.get(genre.get_absolute_url())
        self.assertEqual(detail_response.status_code, 200)
        self.assertContains(detail_response, 'id_genre_name')
        self.assertContains(detail_response, 'id_dmad_genre')
        self.assertNotContains(detail_response, '<select name="dmad_genre"')

    def test_instrument_form_uses_htmx_search_for_dmad_instrument(self):
        create_page = self.client.get(reverse('dmont:instrument_create'))
        self.assertContains(create_page, '<input type="hidden" name="dmad_instrument"')
        self.assertNotContains(create_page, '<select name="dmad_instrument"')

    def test_subject_term_search_view(self):
        search_url = reverse('dmont:subject_term_search')
        response = self.client.get(search_url, {
            'q': 'term',
            'field_name': 'dmad_genre',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'selectDmontSubjectTerm(')
        self.assertContains(response, 'dmad_genre')
        self.assertContains(response, 'term')

        empty_response = self.client.get(search_url, {'q': ''})
        self.assertEqual(empty_response.status_code, 200)
        self.assertNotContains(empty_response, 'selectDmontSubjectTerm(')

    def test_instrument_create_and_detail_views(self):
        create_url = reverse('dmont:instrument_create')
        response = self.client.post(create_url, {
            'name': 'Viola',
            'definition': 'bowed string instrument',
            'abbreviation': 'va',
            'dmad_instrument': self.subject_term.pk,
        })
        instrument = Instrument.objects.get(abbreviation='va')
        self.assertRedirects(
            response,
            reverse('dmont:instrument_update', kwargs={'pk': instrument.pk}),
        )

        detail_response = self.client.get(instrument.get_absolute_url())
        self.assertEqual(detail_response.status_code, 200)
        self.assertContains(detail_response, 'id_abbreviation')
        self.assertContains(detail_response, 'id_dmad_instrument')

    def _assignment_formset_data(self, *, total_forms, initial_forms, **fields):
        data = {
            'instrument_assignments-TOTAL_FORMS': str(total_forms),
            'instrument_assignments-INITIAL_FORMS': str(initial_forms),
            'instrument_assignments-MIN_NUM_FORMS': '0',
            'instrument_assignments-MAX_NUM_FORMS': '1000',
        }
        data.update(fields)
        return data

    def _existing_assignment_data(self, **overrides):
        data = {
            'instrument_assignments-0-id': str(self.assignment.pk),
            'instrument_assignments-0-instrument': str(self.instrument.pk),
            'instrument_assignments-0-quantity': '24',
        }
        data.update(overrides)
        return data

    def test_medium_of_performance_detail_view_updates_assignments(self):
        detail_response = self.client.get(self.medium.get_absolute_url())
        self.assertEqual(detail_response.status_code, 200)
        self.assertContains(detail_response, 'instrument_assignments-TOTAL_FORMS')
        self.assertContains(detail_response, 'id_name')
        self.assertEqual(detail_response.context['formset'].extra, 0)
        self.assertEqual(len(detail_response.context['formset'].forms), 1)
        self.assertNotContains(detail_response, 'instrument_assignments-1-instrument')
        self.assertNotContains(detail_response, 'instrument_assignments-0-DELETE')

        response = self.client.post(
            self.medium.get_absolute_url(),
            {
                'name': 'chamber orchestra',
                **self._assignment_formset_data(
                    total_forms=1,
                    initial_forms=1,
                    **self._existing_assignment_data(
                        **{'instrument_assignments-0-quantity': '20'}
                    ),
                ),
            },
        )
        self.assertRedirects(response, self.medium.get_absolute_url())
        self.medium.refresh_from_db()
        self.assignment.refresh_from_db()
        self.assertEqual(self.medium.name, 'chamber orchestra')
        self.assertEqual(self.assignment.quantity, 20)

    def test_medium_of_performance_adds_and_deletes_assignments_with_buttons(self):
        viola = Instrument.objects.create(name='Viola', abbreviation='va')
        url = self.medium.get_absolute_url()

        page = self.client.get(url)
        self.assertContains(page, 'name="add-instrument"')
        self.assertContains(page, 'instrument anlegen')
        self.assertContains(page, 'name="remove-instrument"')
        self.assertContains(page, 'class="btn btn-outline btn-primary"')

        response = self.client.post(
            url,
            {
                'name': 'chamber orchestra',
                'add-instrument': '',
                **self._assignment_formset_data(
                    total_forms=1,
                    initial_forms=1,
                    **self._existing_assignment_data(),
                ),
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'instrument_assignments-1-instrument')
        self.assertContains(response, 'value="chamber orchestra"')
        self.assertEqual(response.context['formset'].extra, 0)

        response = self.client.post(
            url,
            {
                'name': 'chamber orchestra',
                **self._assignment_formset_data(
                    total_forms=2,
                    initial_forms=1,
                    **self._existing_assignment_data(),
                    **{
                        'instrument_assignments-1-instrument': str(viola.pk),
                        'instrument_assignments-1-quantity': '12',
                    },
                ),
            },
        )
        self.assertRedirects(response, url)
        self.medium.refresh_from_db()
        self.assertEqual(self.medium.name, 'chamber orchestra')
        self.assertEqual(
            self.medium.instrument_assignments.get(instrument=viola).quantity,
            12,
        )

        response = self.client.post(url, {
            'remove-instrument': str(self.assignment.pk),
        })
        self.assertRedirects(response, url)
        self.assertFalse(
            MediumOfPerformanceInstrument.objects.filter(
                pk=self.assignment.pk
            ).exists()
        )

    def test_medium_of_performance_rejects_non_positive_quantity(self):
        viola = Instrument.objects.create(name='Viola', abbreviation='va')
        response = self.client.post(self.medium.get_absolute_url(), {
            'name': 'orchestra',
            **self._assignment_formset_data(
                total_forms=2,
                initial_forms=1,
                **self._existing_assignment_data(),
                **{
                    'instrument_assignments-1-instrument': str(viola.pk),
                    'instrument_assignments-1-quantity': '0',
                },
            ),
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(
            MediumOfPerformanceInstrument.objects.filter(
                medium_of_performance=self.medium,
                instrument=viola,
            ).exists()
        )

    def test_delete_view_removes_genre(self):
        response = self.client.post(
            reverse('dmont:genre_delete', kwargs={'pk': self.genre.pk})
        )
        self.assertRedirects(response, reverse('dmont:genre_list'))
        self.assertFalse(Genre.objects.filter(pk=self.genre.pk).exists())

    def test_search_indexes_cover_all_models(self):
        self.assertIs(GenreIndex().get_model(), Genre)
        self.assertIs(InstrumentIndex().get_model(), Instrument)
        self.assertIs(MediumOfPerformanceIndex().get_model(), MediumOfPerformance)


class DmontReverseLinksTest(TestCase):
    def setUp(self):
        self.subject_term = SubjectTerm.objects.create(interim_designator='string term')
        SubjectTermName.objects.create(
            name='string term',
            status=Status.PRIMARY,
            subject_term=self.subject_term,
        )
        self.genre = Genre.objects.create(
            genre_name='string quartet',
            dmad_genre=self.subject_term,
        )
        self.instrument = Instrument.objects.create(
            name='Violine',
            abbreviation='vl',
            dmad_instrument=self.subject_term,
        )
        self.medium = MediumOfPerformance.objects.create(name='string quartet')
        MediumOfPerformanceInstrument.objects.create(
            medium_of_performance=self.medium,
            instrument=self.instrument,
            quantity=2,
        )

    def test_subject_term_reverse_links_to_genres_and_instruments(self):
        links = get_links(self.subject_term)
        urls = {link.url: link for link in links}
        genre_url = reverse(
            'dmont:subject_term_genres',
            kwargs={'pk': self.subject_term.pk},
        )
        instrument_url = reverse(
            'dmont:subject_term_instruments',
            kwargs={'pk': self.subject_term.pk},
        )
        self.assertIn(genre_url, urls)
        self.assertIn(instrument_url, urls)
        self.assertEqual(urls[genre_url].count, 1)
        self.assertEqual(urls[instrument_url].count, 1)

    def test_instrument_reverse_links_to_media_of_performance(self):
        links = get_links(self.instrument)
        url = reverse(
            'dmont:instrument_medium_of_performances',
            kwargs={'pk': self.instrument.pk},
        )
        links_by_url = {link.url: link for link in links}
        self.assertIn(url, links_by_url)
        self.assertEqual(links_by_url[url].count, 1)

    def test_relation_views_list_related_objects(self):
        genre_url = reverse(
            'dmont:subject_term_genres',
            kwargs={'pk': self.subject_term.pk},
        )
        response = self.client.get(genre_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.genre.genre_name)

        instrument_url = reverse(
            'dmont:subject_term_instruments',
            kwargs={'pk': self.subject_term.pk},
        )
        response = self.client.get(instrument_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.instrument.name)

        medium_url = reverse(
            'dmont:instrument_medium_of_performances',
            kwargs={'pk': self.instrument.pk},
        )
        response = self.client.get(medium_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.medium.name)
