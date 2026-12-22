from django.test import TestCase
from django.urls import reverse
from dmad_on_django.models import Status, SubjectTerm, SubjectTermName, Work as DmadWork
from dmad_on_django.registry import get_links
from ..models import (
    Genre,
    Instrument,
    MediumOfPerformance,
    MediumOfPerformanceInstrument,
    Work,
)


class DmontReverseLinksTest(TestCase):
    def setUp(self):
        self.subject_term = SubjectTerm.objects.create(interim_designator='string term')
        SubjectTermName.objects.create(
            name='string term',
            status=Status.PRIMARY,
            subject_term=self.subject_term,
        )
        self.dmad_work = DmadWork.objects.create(interim_designator='dmad work')
        self.genre = Genre.objects.create(
            genre_name='string quartet',
            dmad_genre=self.subject_term,
        )
        self.work = Work.objects.create(
            name='Sinfonie',
            category=Work.Category.MUSIC,
            dmad_work=self.dmad_work,
        )
        self.instrument = Instrument.objects.create(
            name='Violine',
            abbreviation='vlt',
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

    def test_dmad_work_reverse_links_to_dmont_works(self):
        links = get_links(self.dmad_work)
        url = reverse(
            'dmont:dmad_work_works',
            kwargs={'pk': self.dmad_work.pk},
        )
        links_by_url = {link.url: link for link in links}
        self.assertIn(url, links_by_url)
        self.assertEqual(links_by_url[url].count, 1)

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

        work_url = reverse(
            'dmont:dmad_work_works',
            kwargs={'pk': self.dmad_work.pk},
        )
        response = self.client.get(work_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.work.name)
