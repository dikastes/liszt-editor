from django.apps import apps
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from dmad_on_django.models import Status, SubjectTerm, SubjectTermName, Work as DmadWork
from ..models import (
    Genre,
    Instrument,
    MediumOfPerformance,
    MediumOfPerformanceInstrument,
    Note,
    Work,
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
            abbreviation='vlt',
            dmad_instrument=self.subject_term,
        )
        self.assertEqual(str(instrument), 'Violine (vlt)')
        self.assertEqual(instrument.dmad_instrument, self.subject_term)

    def test_instrument_abbreviation_is_unique(self):
        Instrument.objects.create(name='Violine', abbreviation='vlt')
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Instrument.objects.create(name='Other', abbreviation='vlt')

    def test_work_references_dmad_work_and_has_category(self):
        dmad_work = DmadWork.objects.create(interim_designator='dmad work')
        work = Work.objects.create(
            name='Sinfonie',
            definition='definition',
            category=Work.Category.MUSIC,
            dmad_work=dmad_work,
        )

        self.assertEqual(work.dmad_work, dmad_work)
        self.assertEqual(work.category, Work.Category.MUSIC)
        self.assertEqual(
            work.get_absolute_url(),
            reverse('dmont:work_update', kwargs={'pk': work.pk}),
        )
        self.assertIn('Sinfonie', work.get_index_title())

    def test_medium_of_performance_instrument_stores_tuning(self):
        medium = MediumOfPerformance.objects.create(name='orchestra')
        instrument = Instrument.objects.create(name='Violine', abbreviation='vlt')
        assignment = MediumOfPerformanceInstrument.objects.create(
            medium_of_performance=medium,
            instrument=instrument,
            quantity=1,
            tuning=Note.C,
        )

        self.assertEqual(assignment.tuning, Note.C)
        self.assertIn('C', assignment.get_index_title())

    def test_medium_of_performance_has_name_and_instruments_with_quantity(self):
        medium = MediumOfPerformance.objects.create(name='string orchestra')
        violin = Instrument.objects.create(name='Violine', abbreviation='vlt')
        viola = Instrument.objects.create(name='Viola', abbreviation='vat')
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

    def test_same_instrument_can_appear_multiple_times_with_different_tunings(self):
        medium = MediumOfPerformance.objects.create(name='ensemble')
        instrument = Instrument.objects.create(name='Flöte', abbreviation='flt')
        MediumOfPerformanceInstrument.objects.create(
            medium_of_performance=medium,
            instrument=instrument,
            quantity=2,
            tuning=Note.C,
        )
        MediumOfPerformanceInstrument.objects.create(
            medium_of_performance=medium,
            instrument=instrument,
            quantity=1,
            tuning=Note.G,
        )
        assignments = medium.instrument_assignments.filter(instrument=instrument)
        self.assertEqual(assignments.count(), 2)
        self.assertEqual(
            set(assignments.values_list('tuning', flat=True)),
            {Note.C, Note.G},
        )

    def test_quantity_must_be_positive_at_database_level(self):
        medium = MediumOfPerformance.objects.create(name='ensemble')
        instrument = Instrument.objects.create(name='Oboe', abbreviation='obt')
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                MediumOfPerformanceInstrument.objects.create(
                    medium_of_performance=medium,
                    instrument=instrument,
                    quantity=0,
                )

    def test_medium_of_performance_references_dmad_subject_term_as_type(self):
        medium = MediumOfPerformance.objects.create(
            name='chamber orchestra',
            dmad_medium_of_performance_type=self.subject_term,
        )

        self.assertEqual(
            medium.dmad_medium_of_performance_type,
            self.subject_term,
        )
        self.assertIn(
            self.subject_term.get_designator(),
            medium.get_index_title(),
        )

    def test_dmont_entities_define_superordinate_of_same_category(self):
        genre_parent = Genre.objects.create(genre_name='instrumental music')
        genre = Genre.objects.create(
            genre_name='sonata',
            parent=genre_parent,
        )
        instrument_parent = Instrument.objects.create(name='Strings', abbreviation='str')
        instrument = Instrument.objects.create(
            name='Violine',
            abbreviation='vlt',
            parent=instrument_parent,
        )
        medium_parent = MediumOfPerformance.objects.create(name='orchestra')
        medium = MediumOfPerformance.objects.create(
            name='chamber orchestra',
            parent=medium_parent,
        )
        assignment_parent = MediumOfPerformanceInstrument.objects.create(
            medium_of_performance=medium_parent,
        )
        assignment = MediumOfPerformanceInstrument.objects.create(
            medium_of_performance=medium,
            parent=assignment_parent,
        )

        self.assertEqual(genre.parent, genre_parent)
        self.assertIn(genre, genre_parent.children.all())
        self.assertEqual(instrument.parent, instrument_parent)
        self.assertIn(instrument, instrument_parent.children.all())
        self.assertEqual(medium.parent, medium_parent)
        self.assertIn(medium, medium_parent.children.all())
        self.assertEqual(assignment.parent, assignment_parent)
        self.assertIn(assignment, assignment_parent.children.all())
        self.assertNotIn('parent', [field.name for field in Work._meta.get_fields()])

    def test_superordinate_rejects_self_reference_and_cycles(self):
        genre = Genre.objects.create(genre_name='sonata')

        genre.parent = genre
        with self.assertRaises(ValidationError):
            genre.full_clean()

        parent = Genre.objects.create(genre_name='instrumental music')
        genre.parent = parent
        genre.save()
        parent.parent = genre
        with self.assertRaises(ValidationError):
            parent.full_clean()

    def test_empty_instrument_assignments_can_be_saved(self):
        medium = MediumOfPerformance.objects.create(name='ensemble')
        first = MediumOfPerformanceInstrument.objects.create(
            medium_of_performance=medium,
        )
        MediumOfPerformanceInstrument.objects.create(
            medium_of_performance=medium,
        )
        self.assertIsNone(first.instrument)
        self.assertIsNone(first.quantity)
        self.assertIsNone(first.tuning)
        self.assertEqual(medium.instrument_assignments.count(), 2)
