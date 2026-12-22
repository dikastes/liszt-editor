from django.contrib import admin
from django.test import TestCase
from django.urls import reverse
from dmad_on_django.models import Status, SubjectTerm, SubjectTermName, Work as DmadWork, WorkName
from ..models import (
    Genre,
    Instrument,
    MediumOfPerformance,
    MediumOfPerformanceInstrument,
    Note,
    Work,
)
from ..search_indexes import (
    GenreIndex,
    InstrumentIndex,
    MediumOfPerformanceIndex,
    WorkIndex,
)


class DmontViewTest(TestCase):
    def setUp(self):
        self.subject_term = SubjectTerm.objects.create(interim_designator='term')
        SubjectTermName.objects.create(
            name='term',
            status=Status.PRIMARY,
            subject_term=self.subject_term,
        )
        self.dmad_work = DmadWork.objects.create(interim_designator='dmad work')
        self.genre = Genre.objects.create(
            genre_name='symphony',
            dmad_genre=self.subject_term,
        )
        self.instrument = Instrument.objects.create(
            name='Violine',
            abbreviation='vlt',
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
            Work,
            MediumOfPerformance,
            MediumOfPerformanceInstrument,
        ]:
            self.assertTrue(admin.site.is_registered(model))

    def test_list_and_search_views_exist_for_all_models(self):
        entities = [
            'genre',
            'instrument',
            'work',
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

    def test_work_form_uses_htmx_search_for_dmad_work(self):
        create_page = self.client.get(reverse('dmont:work_create'))
        self.assertContains(create_page, '<input type="hidden" name="dmad_work"')
        self.assertNotContains(create_page, '<select name="dmad_work"')
        self.assertContains(create_page, reverse('dmont:dmad_work_search'))

    def test_work_create_and_detail_views(self):
        create_url = reverse('dmont:work_create')
        response = self.client.post(create_url, {
            'name': 'Concerto',
            'definition': 'orchestral work',
            'category': Work.Category.MUSIC,
            'dmad_work': self.dmad_work.pk,
        })
        work = Work.objects.get(name='Concerto')
        self.assertRedirects(
            response,
            reverse('dmont:work_update', kwargs={'pk': work.pk}),
        )

        detail_response = self.client.get(work.get_absolute_url())
        self.assertEqual(detail_response.status_code, 200)
        self.assertContains(detail_response, 'id_name')
        self.assertContains(detail_response, 'id_dmad_work')
        self.assertNotContains(detail_response, '<select name="dmad_work"')

    def test_medium_of_performance_form_uses_htmx_search_for_type(self):
        create_page = self.client.get(reverse('dmont:medium_of_performance_create'))
        self.assertContains(
            create_page,
            '<input type="hidden" name="dmad_medium_of_performance_type"',
        )
        self.assertNotContains(
            create_page,
            '<select name="dmad_medium_of_performance_type"',
        )
        self.assertContains(create_page, reverse('dmont:subject_term_search'))

        response = self.client.post(
            reverse('dmont:medium_of_performance_create'),
            {
                'name': 'string orchestra',
                'dmad_medium_of_performance_type': self.subject_term.pk,
            },
        )
        medium = MediumOfPerformance.objects.get(name='string orchestra')
        self.assertRedirects(
            response,
            reverse('dmont:medium_of_performance_update', kwargs={'pk': medium.pk}),
        )
        self.assertEqual(medium.dmad_medium_of_performance_type, self.subject_term)

    def test_dmont_forms_save_superordinate_of_same_category(self):
        parent_genre = Genre.objects.create(genre_name='instrumental music')
        response = self.client.post(reverse('dmont:genre_create'), {
            'genre_name': 'sonata',
            'definition': '',
            'dmad_genre': '',
            'parent': parent_genre.pk,
        })
        genre = Genre.objects.get(genre_name='sonata')
        self.assertRedirects(
            response,
            reverse('dmont:genre_update', kwargs={'pk': genre.pk}),
        )
        self.assertEqual(genre.parent, parent_genre)

        parent_instrument = Instrument.objects.create(name='Strings', abbreviation='str')
        response = self.client.post(reverse('dmont:instrument_create'), {
            'name': 'Viola',
            'definition': '',
            'abbreviation': 'va2',
            'dmad_instrument': '',
            'parent': parent_instrument.pk,
        })
        instrument = Instrument.objects.get(abbreviation='va2')
        self.assertRedirects(
            response,
            reverse('dmont:instrument_update', kwargs={'pk': instrument.pk}),
        )
        self.assertEqual(instrument.parent, parent_instrument)

    def test_dmad_work_search_view(self):
        WorkName.objects.create(
            work=self.dmad_work,
            name='Sinfonie',
            status=Status.PRIMARY,
        )
        search_url = reverse('dmont:dmad_work_search')
        response = self.client.get(search_url, {
            'q': 'Sinfonie',
            'field_name': 'dmad_work',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'selectDmontDmadWork(')
        self.assertContains(response, 'dmad_work')
        self.assertContains(
            response,
            f"selectDmontDmadWork('dmad_work', '{self.dmad_work.pk}'",
        )

        empty_response = self.client.get(search_url, {'q': ''})
        self.assertEqual(empty_response.status_code, 200)
        self.assertNotContains(empty_response, 'selectDmontDmadWork(')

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
            'abbreviation': 'vat',
            'dmad_instrument': self.subject_term.pk,
        })
        instrument = Instrument.objects.get(abbreviation='vat')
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

    def _form_prefix_by_pk(self, url, pk):
        page = self.client.get(url)
        formset = page.context['formset']
        self.assertEqual(formset.extra, 0)
        return page, next(
            form.prefix
            for form in formset.forms
            if form.instance.pk == pk
        )

    def test_medium_of_performance_adds_and_deletes_assignments_with_buttons(self):
        viola = Instrument.objects.create(name='Viola', abbreviation='vat')
        url = self.medium.get_absolute_url()

        page = self.client.get(url)
        self.assertContains(page, 'name="add-instrument"')
        self.assertContains(page, 'Instrument anlegen')
        self.assertContains(page, 'name="remove-instrument"')
        self.assertContains(page, 'class="btn btn-outline btn-primary"')
        self.assertContains(page, 'border border-black p-3 my-5')

        response = self.client.post(
            url,
            {
                'name': 'orchestra',
                'add-instrument': '',
                **self._assignment_formset_data(
                    total_forms=1,
                    initial_forms=1,
                    **self._existing_assignment_data(),
                ),
            },
        )
        self.assertRedirects(response, url)
        self.assertEqual(self.medium.instrument_assignments.count(), 2)
        empty_assignment = self.medium.instrument_assignments.get(
            instrument__isnull=True
        )
        self.assertIsNone(empty_assignment.instrument)
        self.assertIsNone(empty_assignment.quantity)

        page, existing_prefix = self._form_prefix_by_pk(
            url, self.assignment.pk
        )
        empty_prefix = next(
            form.prefix
            for form in page.context['formset'].forms
            if form.instance.pk == empty_assignment.pk
        )
        self.assertContains(page, f'{empty_prefix}-instrument')
        self.assertEqual(len(page.context['formset'].forms), 2)

        response = self.client.post(
            url,
            {
                'name': 'orchestra',
                **self._assignment_formset_data(total_forms=2, initial_forms=2),
                f'{existing_prefix}-id': str(self.assignment.pk),
                f'{existing_prefix}-instrument': str(self.instrument.pk),
                f'{existing_prefix}-quantity': '24',
                f'{empty_prefix}-id': str(empty_assignment.pk),
                f'{empty_prefix}-instrument': '',
                f'{empty_prefix}-quantity': '',
                f'{empty_prefix}-tuning': '',
            },
        )
        self.assertRedirects(response, url)
        self.assertEqual(self.medium.instrument_assignments.count(), 2)
        empty_assignment.refresh_from_db()
        self.assertIsNone(empty_assignment.instrument)
        self.assertIsNone(empty_assignment.quantity)

        page, existing_prefix = self._form_prefix_by_pk(
            url, self.assignment.pk
        )
        empty_prefix = next(
            form.prefix
            for form in page.context['formset'].forms
            if form.instance.pk == empty_assignment.pk
        )
        response = self.client.post(
            url,
            {
                'name': 'chamber orchestra',
                **self._assignment_formset_data(total_forms=2, initial_forms=2),
                f'{existing_prefix}-id': str(self.assignment.pk),
                f'{existing_prefix}-instrument': str(self.instrument.pk),
                f'{existing_prefix}-quantity': '24',
                f'{empty_prefix}-id': str(empty_assignment.pk),
                f'{empty_prefix}-instrument': str(viola.pk),
                f'{empty_prefix}-quantity': '12',
            },
        )
        self.assertRedirects(response, url)
        self.medium.refresh_from_db()
        self.assertEqual(self.medium.name, 'chamber orchestra')
        self.assertEqual(
            self.medium.instrument_assignments.get(instrument=viola).quantity,
            12,
        )
        self.assertEqual(self.medium.instrument_assignments.count(), 2)

        response = self.client.post(url, {
            'remove-instrument': str(self.assignment.pk),
        })
        self.assertRedirects(response, url)
        self.assertFalse(
            MediumOfPerformanceInstrument.objects.filter(
                pk=self.assignment.pk
            ).exists()
        )

    def test_medium_of_performance_saves_multiple_same_instruments_with_tunings(self):
        url = self.medium.get_absolute_url()
        response = self.client.post(
            url,
            {
                'name': 'orchestra',
                **self._assignment_formset_data(
                    total_forms=2,
                    initial_forms=1,
                    **self._existing_assignment_data(
                        **{'instrument_assignments-0-tuning': Note.C}
                    ),
                    **{
                        'instrument_assignments-1-instrument': str(self.instrument.pk),
                        'instrument_assignments-1-quantity': '2',
                        'instrument_assignments-1-tuning': Note.G,
                    },
                ),
            },
        )
        self.assertRedirects(response, url)
        assignments = self.medium.instrument_assignments.filter(
            instrument=self.instrument
        )
        self.assertEqual(assignments.count(), 2)
        self.assertEqual(
            set(assignments.values_list('tuning', flat=True)),
            {Note.C, Note.G},
        )

    def test_medium_of_performance_rejects_non_positive_quantity(self):
        viola = Instrument.objects.create(name='Viola', abbreviation='vat')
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

    def test_medium_of_performance_detail_view_saves_tuning(self):
        url = self.medium.get_absolute_url()
        page = self.client.get(url)
        self.assertContains(page, 'instrument_assignments-0-tuning')
        self.assertContains(page, '<option value="C">C</option>')
        self.assertNotContains(page, 'scordatura')

        response = self.client.post(
            url,
            {
                'name': 'orchestra',
                **self._assignment_formset_data(
                    total_forms=1,
                    initial_forms=1,
                    **self._existing_assignment_data(
                        **{'instrument_assignments-0-tuning': Note.C}
                    ),
                ),
            },
        )
        self.assertRedirects(response, url)
        self.assignment.refresh_from_db()
        self.assertEqual(self.assignment.tuning, Note.C)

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
        self.assertIs(WorkIndex().get_model(), Work)
