from django.test import TestCase
from django.urls import reverse
from dmad_on_django.models import Corporation, Person, Place, SubjectTerm, SubjectTermName
from dmont.models import Work as DmontWork
from dmrism.models import ItemSignature, Publication, PublicationPlace
from ..models import (
    Manifestation,
    Item,
    Library,
    Work,
    Expression,
)


class ReverseRelationViewsTest(TestCase):

    def setUp(self):
        self.corporation = Corporation.objects.create(interim_designator='Corp')
        self.person = Person.objects.create(interim_designator='Person')
        self.place = Place.objects.create(interim_designator='Place')
        self.subject_term = SubjectTerm.objects.create(interim_designator='Term')
        SubjectTermName.objects.create(
            subject_term=self.subject_term, name='Term',
        )
        self.dmont_work = DmontWork.objects.create(name='Dmont Work', category=DmontWork.Category.MUSIC)

    def _get(self, name, obj):
        return self.client.get(reverse(f'edwoca:{name}', kwargs={'pk': obj.pk}))

    def test_all_relation_views_resolve(self):
        relations = [
            (self.corporation, [
                'corporation_stitched_manifestations',
                'corporation_published_manifestations',
                'corporation_library_items',
                'corporation_provenance_items',
                'corporation_letters_sent',
                'corporation_letters_received',
                'corporation_referencing_works',
                'corporation_referencing_expressions',
            ]),
            (self.person, [
                'person_provenance_items',
                'person_item_handwritings',
                'person_annotation_handwritings',
                'person_manifestation_title_handwritings',
                'person_letters_sent',
                'person_letters_received',
                'person_referencing_works',
                'person_referencing_expressions',
            ]),
            (self.place, [
                'place_published_manifestations',
                'place_item_person_dedications',
                'place_item_corporation_dedications',
                'place_manifestation_person_dedications',
                'place_manifestation_corporation_dedications',
                'place_item_places',
                'place_manifestation_places',
                'place_letters_sent',
                'place_letters_received',
                'place_works',
                'place_referencing_works',
                'place_referencing_expressions',
            ]),
            (self.subject_term, [
                'subject_term_referencing_works',
                'subject_term_referencing_expressions',
            ]),
            (self.dmont_work, [
                'work_referencing_works',
                'work_referencing_expressions',
            ]),
        ]

        for obj, names in relations:
            for name in names:
                with self.subTest(name=name):
                    response = self._get(name, obj)
                    self.assertEqual(response.status_code, 200)

    def test_corporation_stitched_manifestations(self):
        manifestation = Manifestation.objects.create(stitcher=self.corporation)

        response = self._get(
            'corporation_stitched_manifestations', self.corporation
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context['object_list']), 1)
        self.assertIn(manifestation, response.context['object_list'])

    def test_library_items_are_distinct(self):
        library = Library.objects.create(corporation=self.corporation)
        manifestation = Manifestation.objects.create()
        item = Item.objects.create(manifestation=manifestation)
        ItemSignature.objects.create(
            item=item, library=library, signature='A',
            status=ItemSignature.Status.CURRENT,
        )
        ItemSignature.objects.create(
            item=item, library=library, signature='B',
            status=ItemSignature.Status.FORMER,
        )

        response = self._get('corporation_library_items', self.corporation)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context['object_list']), 1)
        self.assertIn(item, response.context['object_list'])

    def test_published_manifestations_are_distinct(self):
        manifestation = Manifestation.objects.create()
        first_publication = Publication.objects.create(manifestation=manifestation)
        second_publication = Publication.objects.create(manifestation=manifestation)
        PublicationPlace.objects.create(
            publication=first_publication, place=self.place
        )
        PublicationPlace.objects.create(
            publication=second_publication, place=self.place
        )

        response = self._get(
            'place_published_manifestations', self.place
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context['object_list']), 1)
        self.assertIn(manifestation, response.context['object_list'])

    def test_referencing_works_for_dmont_work(self):
        work = Work.objects.create()
        work.reference_works.add(self.dmont_work)

        response = self._get('work_referencing_works', self.dmont_work)

        self.assertEqual(response.status_code, 200)
        self.assertIn(work, response.context['object_list'])

    def test_referencing_expressions(self):
        expression = Expression.objects.create(
            incipit_music='',
            incipit_text='',
            period_comment='',
            history='',
        )
        expression.reference_works.add(self.dmont_work)
        expression.reference_persons.add(self.person)
        expression.reference_corporations.add(self.corporation)
        expression.reference_places.add(self.place)
        expression.reference_subject_terms.add(self.subject_term)

        relations = [
            ('work_referencing_expressions', self.dmont_work),
            ('person_referencing_expressions', self.person),
            ('corporation_referencing_expressions', self.corporation),
            ('place_referencing_expressions', self.place),
            ('subject_term_referencing_expressions', self.subject_term),
        ]
        for name, obj in relations:
            with self.subTest(name=name):
                response = self._get(name, obj)
                self.assertEqual(response.status_code, 200)
                self.assertIn(expression, response.context['object_list'])

    def test_detail_menu_shows_expression_reverse_links(self):
        expression = Expression.objects.create(
            incipit_music='',
            incipit_text='',
            period_comment='',
            history='',
        )
        expression.reference_persons.add(self.person)

        response = self.client.get(reverse(
            'dmad_on_django:person_update',
            kwargs={'pk': self.person.pk},
        ))

        self.assertEqual(response.status_code, 200)
        link_urls = [link.url for link in response.context['reverse_links']]
        self.assertIn(
            reverse(
                'edwoca:person_referencing_expressions',
                kwargs={'pk': self.person.pk},
            ),
            link_urls,
        )


    def test_detail_menu_shows_links_and_hides_delete(self):
        Manifestation.objects.create(stitcher=self.corporation)

        response = self.client.get(reverse(
            'dmad_on_django:corporation_update',
            kwargs={'pk': self.corporation.pk},
        ))

        self.assertEqual(response.status_code, 200)
        link_urls = [link.url for link in response.context['reverse_links']]
        self.assertIn(
            reverse(
                'edwoca:corporation_stitched_manifestations',
                kwargs={'pk': self.corporation.pk},
            ),
            link_urls,
        )
        delete_url = reverse(
            'dmad_on_django:corporation_delete',
            kwargs={'pk': self.corporation.pk},
        )
        self.assertNotIn(delete_url, response.content.decode())

    def test_detail_menu_hides_empty_links_and_shows_delete(self):
        corporation = Corporation.objects.create(interim_designator='Empty')

        response = self.client.get(reverse(
            'dmad_on_django:corporation_update',
            kwargs={'pk': corporation.pk},
        ))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['reverse_links'], [])
        delete_url = reverse(
            'dmad_on_django:corporation_delete',
            kwargs={'pk': corporation.pk},
        )
        self.assertIn(delete_url, response.content.decode())

    def test_delete_is_blocked_when_reverse_links_exist(self):
        Manifestation.objects.create(stitcher=self.corporation)
        delete_url = reverse(
            'dmad_on_django:corporation_delete',
            kwargs={'pk': self.corporation.pk},
        )

        response = self.client.get(delete_url)

        self.assertRedirects(response, self.corporation.get_absolute_url())

    def test_delete_is_allowed_without_reverse_links(self):
        corporation = Corporation.objects.create(interim_designator='Empty')
        delete_url = reverse(
            'dmad_on_django:corporation_delete',
            kwargs={'pk': corporation.pk},
        )

        response = self.client.get(delete_url)

        self.assertEqual(response.status_code, 200)
