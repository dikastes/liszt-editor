from django.test import TestCase
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from dmad_on_django.models import Corporation, Person, Place, SubjectTerm, SubjectTermName, Work as DmadWork
from dmrism.models import ItemSignature, Publication, PublicationPlace, RelatedExpression
from .models import Manifestation, Item, Library, Work

# Create your tests here.

class PrintCreationTest(TestCase):

    def test_print_creation_workflow(self):
        working_title = 'working title'
        print_title = 'print title'
        publisher = Corporation.objects.create()
        plate_number = '200'
        form_data = {
                'working_title': working_title,
                'source_title': print_title,
                'publisher': publisher.pk,
                'plate_number': plate_number
            }

        url = reverse('edwoca:manifestation_create')
        response = self.client.post(url, data=form_data)

        self.assertEqual(response.status_code, 302)

        expression_relation = RelatedExpression.objects.filter(working_title = working_title).first()
        self.assertIsNotNone(expression_relation)
        self.assertIsNotNone(expression_relation.manifestation)

        manifestation = expression_relation.manifestation

        self.assertEqual(manifestation.source_title, print_title)
        self.assertEqual(manifestation.source_type, Manifestation.SourceType.PRINT)
        self.assertEqual(manifestation.publications.first().publisher, publisher)
        self.assertEqual(manifestation.plate_number, plate_number)

        collection_working_title = 'collection working title'
        collection_print_title = 'collection print title'
        collection_publisher = Corporation.objects.create()
        collection_plate_number = '400'
        collection_form_data = {
                'working_title': collection_working_title,
                'source_title': collection_print_title,
                'publisher': collection_publisher.pk,
                'plate_number': collection_plate_number
            }

        collection_url = reverse('edwoca:manifestation_collection_create')
        collection_response = self.client.post(collection_url, data=collection_form_data)

        self.assertEqual(collection_response.status_code, 302)

        collection_expression_relation = RelatedExpression.objects.filter(working_title = collection_working_title).first()
        self.assertIsNotNone(collection_expression_relation)
        self.assertIsNotNone(collection_expression_relation.manifestation)

        collection_manifestation = collection_expression_relation.manifestation

        self.assertEqual(collection_manifestation.source_title, collection_print_title)
        self.assertEqual(collection_manifestation.source_type, Manifestation.SourceType.PRINT)
        self.assertEqual(collection_manifestation.publications.first().publisher, collection_publisher)
        self.assertEqual(collection_manifestation.plate_number, collection_plate_number)

        only_print_title = 'only print title'
        form_data = {
                'source_title': only_print_title,
                'publisher': publisher.pk,
                'plate_number': plate_number
            }

        url = reverse('edwoca:manifestation_create')
        response = self.client.post(url, data=form_data)

        self.assertEqual(response.status_code, 302)

        manifestation = Manifestation.objects.get(source_title = only_print_title)

        self.assertIsNotNone(manifestation)
        self.assertEqual(manifestation.publications.first().publisher, publisher)
        self.assertEqual(manifestation.plate_number, plate_number)

class SingletonCreationTest(TestCase):

    def test_singleton_creation_workflow(self):
        library = Library.objects.create()
        signature = 'signature'
        test_title = 'test title'

        form_data = {
            'working_title': test_title,
            'library': library.pk,
            'signature': signature
        }

        url = reverse('edwoca:singleton_create')
        response = self.client.post(url, data=form_data)

        self.assertEqual(response.status_code, 302)

        expression_relation = RelatedExpression.objects.filter(working_title = test_title).first()
        self.assertIsNotNone(expression_relation)
        self.assertIsNotNone(expression_relation.manifestation)

        manifestation = expression_relation.manifestation

        self.assertEqual(manifestation.items.count(), 1)
        self.assertEqual(manifestation.items.first().signatures.first().library, library)
        self.assertEqual(manifestation.items.first().signatures.first().signature, signature)


class CollectionRelationsTest(TestCase):

    def test_collection_relations_view(self):
        m = Manifestation.objects.create(is_collection=True)

        url = reverse('edwoca:manifestation_relations', kwargs={'pk': m.pk})

        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)


class PrintCopyTest(TestCase):

    def test_print_copy_workflow(self):
        copy_title = 'test_copy_workflow_title'
        copied_title = f'{_("copy of")} {copy_title}'
        publisher = Corporation.objects.create()
        m = Manifestation.objects.create(source_type = 'PRT')
        RelatedExpression.objects.create(working_title = copy_title, manifestation = m)
        Publication.objects.create(manifestation = m, publisher = publisher)

        url = reverse('edwoca:manifestation_copy', kwargs={'pk': m.pk})

        response = self.client.get(url)

        self.assertEqual(response.status_code, 302)

        expression_relation = RelatedExpression.objects.filter(working_title = copied_title).first()
        self.assertIsNotNone(expression_relation)
        self.assertIsNotNone(expression_relation.manifestation)

        copy = expression_relation.manifestation

        self.assertEqual(m.source_type, copy.source_type)

        RelatedExpression.objects.filter(working_title = copied_title).first()
        self.assertIsNotNone(expression_relation)
        self.assertIsNotNone(expression_relation.manifestation)

        copy = expression_relation.manifestation
        copied_publisher = copy.publications.first().publisher

        self.assertEqual(publisher, copied_publisher)


class ModifiedPrintCopyTest(TestCase):

    def test_print_copy_workflow(self):
        copy_title = 'test_copy_workflow_title'
        copied_title = f'{_("copy of")} {copy_title}'
        publisher = Corporation.objects.create()
        m = Manifestation.objects.create(source_type = 'MPR')
        Item.objects.create(source_type = 'MPR', manifestation = m)
        RelatedExpression.objects.create(working_title = copy_title, manifestation = m)
        Publication.objects.create(manifestation = m, publisher = publisher)

        url = reverse('edwoca:manifestation_copy', kwargs={'pk': m.pk})

        response = self.client.get(url)

        self.assertEqual(response.status_code, 302)

        expression_relation = RelatedExpression.objects.filter(working_title = copied_title).first()
        self.assertIsNotNone(expression_relation)
        self.assertIsNotNone(expression_relation.manifestation)

        copy = expression_relation.manifestation

        self.assertEqual(m.source_type, copy.source_type)
        self.assertEqual(m.items.first().source_type, copy.items.first().source_type)

        RelatedExpression.objects.filter(working_title = copied_title).first()
        self.assertIsNotNone(expression_relation)
        self.assertIsNotNone(expression_relation.manifestation)

        copy = expression_relation.manifestation
        copied_publisher = copy.publications.first().publisher

        self.assertEqual(publisher, copied_publisher)


class ManuscriptCopyTest(TestCase):

    def test_manuscript_copy_workflow(self):
        copy_title = 'test_copy_workflow_title'
        copied_title = f'{_("copy of")} {copy_title}'
        m = Manifestation.objects.create(is_singleton = True)
        RelatedExpression.objects.create(working_title = copy_title, manifestation = m)
        Item.objects.create(manifestation = m)

        url = reverse('edwoca:manifestation_copy', kwargs={'pk': m.pk})

        response = self.client.get(url)

        self.assertEqual(response.status_code, 302)

        expression_relation = RelatedExpression.objects.filter(working_title = copied_title).first()
        self.assertIsNotNone(expression_relation)
        self.assertIsNotNone(expression_relation.manifestation)

        copy = expression_relation.manifestation

        self.assertEqual(copy.items.count(), 1)


"""
class TitleModelTests(TestCase):
    title = 'example title'
    language = Language['DE']
    status = Status.PRIMARY
    expected = '<title lang="de">%s</title>' % title

    def test_title_yields_correct_mei(self):
        future_title = Title(
            title=self.title,
            language=self.language,
            status=self.status
        )

        self.assertEquals(
            ET.tostring(future_title.to_mei()),
            self.expected.encode(encoding='utf-8')
        )

    def test_alternative_title_is_rendered_correctly_in_mei(self):
        status = Status.ALTERNATIVE
        future_title = Title(
            title=self.title,
            language=self.language,
            status=status
        )
        expected = '<title type="alternative" lang="de">%s</title>' % self.title

        self.assertEquals(
            ET.tostring(future_title.to_mei()),
            expected.encode(encoding='utf-8')
        )

class ContributorModelTests(TestCase):
    name = 'example name'
    gnd_id = '125Y'
    work_catalog_number = 'A3'
    role = Contributor.Role.COMPOSER
    expected = '<persName role="%s" auth="GND" auth.uri="d-nb.info/gnd" codedval="%s">%s</persName>' % \
        (role, gnd_id, name)

    def test_contributor_yields_correct_mei(self):
        future_person = Person(name=self.name, gnd_id=self.gnd_id)
        future_work = Work(id=1, gnd_id=self.gnd_id, work_catalog_number=self.work_catalog_number)
        future_work.save()
        future_work.titles.create(
            title=TitleModelTests.title,
            language=TitleModelTests.language,
            status=TitleModelTests.status
                )
        future_contributor = Contributor(person=future_person, work=future_work, role=self.role)

        self.assertEquals(
            ET.tostring(future_contributor.to_mei()),
            self.expected.encode(encoding='utf-8')
        )

class WorkModelTests(TestCase):
    gnd_id = '123X'
    work_catalog_number = 'A3'
    history = 'example history'

    def test_work_yields_correct_mei(self):
        future_work = Work(
            id = 1,
            gnd_id = self.gnd_id,
            work_catalog_number = self.work_catalog_number,
            history = self.history
        )
        future_work.save()

        future_work.titles.create(
            title=TitleModelTests.title,
            language=TitleModelTests.language,
            status=TitleModelTests.status
        )

        expected = '<work>%s<identifier label="GND">%s</identifier><identifier label="LQWV">%s</identifier><history>%s</history></work>' % \
            (
                TitleModelTests.expected,
                self.gnd_id,
                self.work_catalog_number,
                self.history
            )

        self.assertEquals(
            ET.tostring(future_work.to_mei()),
            expected.encode(encoding='utf-8')
        )
"""


class ReverseRelationViewsTest(TestCase):

    def setUp(self):
        self.corporation = Corporation.objects.create(interim_designator='Corp')
        self.person = Person.objects.create(interim_designator='Person')
        self.place = Place.objects.create(interim_designator='Place')
        self.subject_term = SubjectTerm.objects.create(interim_designator='Term')
        SubjectTermName.objects.create(
            subject_term=self.subject_term, name='Term',
        )
        self.dmad_work = DmadWork.objects.create(interim_designator='Dmad Work')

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
            ]),
            (self.person, [
                'person_provenance_items',
                'person_item_handwritings',
                'person_annotation_handwritings',
                'person_manifestation_title_handwritings',
                'person_letters_sent',
                'person_letters_received',
                'person_referencing_works',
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
            ]),
            (self.subject_term, [
                'subject_term_referencing_works',
            ]),
            (self.dmad_work, [
                'work_referencing_works',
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

    def test_referencing_works_for_dmad_work(self):
        work = Work.objects.create()
        work.reference_works.add(self.dmad_work)

        response = self._get('work_referencing_works', self.dmad_work)

        self.assertEqual(response.status_code, 200)
        self.assertIn(work, response.context['object_list'])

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
