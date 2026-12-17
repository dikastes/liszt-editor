from django.test import TestCase
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from dmad_on_django.models import Corporation, Person, Place, SubjectTerm, SubjectTermName, Work as DmadWork
from dmrism.models import ItemSignature, Publication, PublicationPlace, RelatedExpression, ItemPlace, ManifestationPlace
from .models import (
    Manifestation,
    Item,
    Library,
    Work,
    Expression,
    Movement,
    Meter,
    ReferenceWork,
    ExpressionReferenceWork,
    ExpressionReferencePerson,
    ExpressionReferenceCorporation,
    ExpressionReferencePlace,
    ExpressionReferenceSubjectTerm,
)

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
            (self.dmad_work, [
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

    def test_referencing_works_for_dmad_work(self):
        work = Work.objects.create()
        work.reference_works.add(self.dmad_work)

        response = self._get('work_referencing_works', self.dmad_work)

        self.assertEqual(response.status_code, 200)
        self.assertIn(work, response.context['object_list'])

    def test_referencing_expressions(self):
        expression = Expression.objects.create(
            incipit_music='',
            incipit_text='',
            period_comment='',
            history='',
        )
        expression.reference_works.add(self.dmad_work)
        expression.reference_persons.add(self.person)
        expression.reference_corporations.add(self.corporation)
        expression.reference_places.add(self.place)
        expression.reference_subject_terms.add(self.subject_term)

        relations = [
            ('work_referencing_expressions', self.dmad_work),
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


class WorkReferencesTest(TestCase):

    def setUp(self):
        self.work = Work.objects.create()
        self.dmad_work = DmadWork.objects.create(interim_designator='Dmad Work')

    def test_references_page_add_save_and_remove(self):
        url = reverse('edwoca:work_references', kwargs={'pk': self.work.pk})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'reference_works')

        add_response = self.client.post(
            reverse('edwoca:htmx_update'),
            {
                'app': 'edwoca',
                'model_name': 'work',
                'target_app': 'dmad',
                'target_model': 'work',
                'model_id': self.work.pk,
                'target_model_id': self.dmad_work.pk,
                'field_name': 'reference_works',
                'label': 'reference work',
                'multiplicity': 'multiple',
            },
        )
        self.assertEqual(add_response.status_code, 200)
        relation = ReferenceWork.objects.get(work=self.work)
        self.assertEqual(relation.reference_work, self.dmad_work)

        save_response = self.client.post(
            url,
            {
                'private_reference_comment': 'Reference note',
                f'reference-work-{relation.pk}-reference_type': 'RV',
            },
        )
        self.assertRedirects(save_response, url)
        relation.refresh_from_db()
        self.work.refresh_from_db()
        self.assertEqual(relation.reference_type, 'RV')
        self.assertEqual(self.work.private_reference_comment, 'Reference note')

        remove_response = self.client.post(
            url,
            {'delete-reference-work': relation.pk},
        )
        self.assertRedirects(remove_response, url)
        self.assertFalse(ReferenceWork.objects.filter(pk=relation.pk).exists())


class ExpressionReferencesTest(TestCase):

    def setUp(self):
        self.expression = Expression.objects.create(
            incipit_music='',
            incipit_text='',
            period_comment='',
            history='',
        )
        self.corporation = Corporation.objects.create(interim_designator='Corp')
        self.person = Person.objects.create(interim_designator='Person')
        self.place = Place.objects.create(interim_designator='Place')
        self.subject_term = SubjectTerm.objects.create(interim_designator='Term')
        SubjectTermName.objects.create(
            subject_term=self.subject_term, name='Term',
        )
        self.dmad_work = DmadWork.objects.create(interim_designator='Dmad Work')

    def test_references_page_and_menu_link(self):
        response = self.client.get(reverse(
            'edwoca:expression_references',
            kwargs={'pk': self.expression.pk},
        ))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'private_reference_comment')

        detail_response = self.client.get(reverse(
            'edwoca:expression_detail',
            kwargs={'pk': self.expression.pk},
        ))
        self.assertEqual(detail_response.status_code, 200)
        self.assertContains(
            detail_response,
            reverse(
                'edwoca:expression_references',
                kwargs={'pk': self.expression.pk},
            ),
        )

    def test_add_references_via_htmx(self):
        targets = [
            ('work', self.dmad_work, 'reference_works'),
            ('person', self.person, 'reference_persons'),
            ('corporation', self.corporation, 'reference_corporations'),
            ('place', self.place, 'reference_places'),
            ('subjectterm', self.subject_term, 'reference_subject_terms'),
        ]

        for target_model, target, field_name in targets:
            with self.subTest(field_name=field_name):
                response = self.client.post(
                    reverse('edwoca:htmx_update'),
                    {
                        'app': 'edwoca',
                        'model_name': 'expression',
                        'target_app': 'dmad',
                        'target_model': target_model,
                        'model_id': self.expression.pk,
                        'target_model_id': target.pk,
                        'field_name': field_name,
                        'label': field_name,
                        'multiplicity': 'multiple',
                    },
                )
                self.assertEqual(response.status_code, 200)
                self.assertTrue(
                    getattr(self.expression, field_name).filter(pk=target.pk).exists()
                )

    def test_save_reference_type_and_comment(self):
        relation = ExpressionReferenceWork.objects.create(
            expression=self.expression,
            reference_work=self.dmad_work,
        )

        response = self.client.post(
            reverse('edwoca:expression_references', kwargs={'pk': self.expression.pk}),
            {
                'private_reference_comment': 'Reference note',
                f'reference-work-{relation.pk}-reference_type': 'FA',
            },
        )

        self.assertRedirects(
            response,
            reverse('edwoca:expression_references', kwargs={'pk': self.expression.pk}),
        )
        relation.refresh_from_db()
        self.expression.refresh_from_db()
        self.assertEqual(relation.reference_type, 'FA')
        self.assertEqual(self.expression.private_reference_comment, 'Reference note')

    def test_remove_references(self):
        associations = [
            (
                ExpressionReferenceWork,
                'work',
                'reference_work',
                self.dmad_work,
            ),
            (
                ExpressionReferencePerson,
                'person',
                'reference_person',
                self.person,
            ),
            (
                ExpressionReferenceCorporation,
                'corporation',
                'reference_corporation',
                self.corporation,
            ),
            (
                ExpressionReferencePlace,
                'place',
                'reference_place',
                self.place,
            ),
            (
                ExpressionReferenceSubjectTerm,
                'subject_term',
                'reference_subject_term',
                self.subject_term,
            ),
        ]

        for relation_model, category, field, target in associations:
            with self.subTest(category=category):
                relation = relation_model.objects.create(
                    expression=self.expression,
                    **{field: target}
                )
                delete_string = f'delete-reference-{category.replace("_", "-")}'
                response = self.client.post(
                    reverse(
                        'edwoca:expression_references',
                        kwargs={'pk': self.expression.pk},
                    ),
                    {delete_string: relation.pk},
                )
                self.assertRedirects(
                    response,
                    reverse(
                        'edwoca:expression_references',
                        kwargs={'pk': self.expression.pk},
                    ),
                )
                self.assertFalse(relation_model.objects.filter(pk=relation.pk).exists())


class MovementMeterTest(TestCase):

    def setUp(self):
        self.expression = Expression.objects.create(
            incipit_music='',
            incipit_text='',
            period_comment='',
            history='',
        )
        self.movement = Movement.objects.create(expression=self.expression)

    def test_add_update_and_remove_multiple_meters(self):
        url = reverse('edwoca:expression_movements', kwargs={'pk': self.expression.pk})

        response = self.client.post(url, {'add-meter': self.movement.pk})
        self.assertRedirects(response, url)
        self.assertEqual(self.movement.meters.count(), 1)

        response = self.client.post(url, {'add-meter': self.movement.pk})
        self.assertRedirects(response, url)
        self.assertEqual(self.movement.meters.count(), 2)

        first_meter, second_meter = self.movement.meters.order_by('pk')
        response = self.client.post(url, {
            f'movement-{self.movement.pk}-title': 'Satz 1',
            f'meter-{first_meter.pk}-numerator': '3',
            f'meter-{first_meter.pk}-denominator': '4',
            f'meter-{first_meter.pk}-symbol': '',
            f'meter-{second_meter.pk}-numerator': '6',
            f'meter-{second_meter.pk}-denominator': '8',
            f'meter-{second_meter.pk}-symbol': '',
        })
        self.assertRedirects(response, url)

        first_meter.refresh_from_db()
        second_meter.refresh_from_db()
        self.assertEqual((first_meter.numerator, first_meter.denominator), (3, 4))
        self.assertEqual((second_meter.numerator, second_meter.denominator), (6, 8))

        response = self.client.post(url, {
            f'movement-{self.movement.pk}-title': 'Satz 1',
            f'meter-{first_meter.pk}-numerator': '3',
            f'meter-{first_meter.pk}-denominator': '4',
            f'meter-{first_meter.pk}-symbol': '',
            'delete-meter': second_meter.pk,
        })
        self.assertRedirects(response, url)
        self.assertFalse(Meter.objects.filter(pk=second_meter.pk).exists())
        self.assertEqual(self.movement.meters.count(), 1)

    def test_meter_symbol_requests_set_numeric_fields_to_zero(self):
        meter = Meter.objects.create(
            movement=self.movement,
            numerator=3,
            denominator=4,
        )

        common_url = reverse(
            'edwoca:meter_symbol',
            kwargs={'pk': meter.pk, 'symbol': 'common'},
        )
        response = self.client.post(common_url)

        self.assertEqual(response.status_code, 200)
        meter.refresh_from_db()
        self.assertEqual(meter.symbol, Meter.Symbol.COMMON)
        self.assertEqual(meter.numerator, 0)
        self.assertEqual(meter.denominator, 0)

        html = response.content.decode()
        clear_url = reverse(
            'edwoca:meter_symbol',
            kwargs={'pk': meter.pk, 'symbol': 'clear'},
        )
        cut_url = reverse(
            'edwoca:meter_symbol',
            kwargs={'pk': meter.pk, 'symbol': 'cut'},
        )
        self.assertIn(f'id="meter-{meter.pk}"', html)
        self.assertIn(clear_url, html)
        self.assertNotIn(cut_url, html)
        self.assertIn('value="0"', html)
        self.assertIn(' hidden"', html)

        cut_url = reverse(
            'edwoca:meter_symbol',
            kwargs={'pk': meter.pk, 'symbol': 'cut'},
        )
        response = self.client.post(cut_url)

        self.assertEqual(response.status_code, 200)
        meter.refresh_from_db()
        self.assertEqual(meter.symbol, Meter.Symbol.CUT)
        self.assertEqual(meter.numerator, 0)
        self.assertEqual(meter.denominator, 0)
        self.assertNotIn(common_url, response.content.decode())

        clear_url = reverse(
            'edwoca:meter_symbol',
            kwargs={'pk': meter.pk, 'symbol': 'clear'},
        )
        response = self.client.post(clear_url)

        self.assertEqual(response.status_code, 200)
        meter.refresh_from_db()
        self.assertIsNone(meter.symbol)
        html = response.content.decode()
        self.assertIn(common_url, html)
        self.assertIn(cut_url, html)
        self.assertNotIn(clear_url, html)

    def test_movement_page_renders_meter_controls(self):
        meter = Meter.objects.create(
            movement=self.movement,
            numerator=3,
            denominator=4,
        )
        response = self.client.get(reverse(
            'edwoca:expression_movements',
            kwargs={'pk': self.expression.pk},
        ))

        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        self.assertIn(f'id="meter-{meter.pk}"', html)
        self.assertIn('name="add-meter"', html)
        self.assertIn('value="3"', html)
        self.assertIn('value="4"', html)
        self.assertIn(
            reverse('edwoca:meter_symbol', kwargs={'pk': meter.pk, 'symbol': 'common'}),
            html,
        )
        self.assertIn(
            reverse('edwoca:meter_symbol', kwargs={'pk': meter.pk, 'symbol': 'cut'}),
            html,
        )


class HistoryRemovePlaceTest(TestCase):

    def test_item_history_removes_place(self):
        manifestation = Manifestation.objects.create(is_singleton=True)
        item = Item.objects.create(manifestation=manifestation)
        place = Place.objects.create()
        place_relation = ItemPlace.objects.create(item=item, place=place)

        url = reverse('edwoca:item_history', kwargs={'pk': item.pk})
        response = self.client.post(url, {'remove-place': place_relation.pk})

        self.assertRedirects(response, url)
        self.assertFalse(ItemPlace.objects.filter(pk=place_relation.pk).exists())

    def test_manifestation_history_removes_place(self):
        manifestation = Manifestation.objects.create()
        place = Place.objects.create()
        place_relation = ManifestationPlace.objects.create(manifestation=manifestation, place=place)

        url = reverse('edwoca:manifestation_history', kwargs={'pk': manifestation.pk})
        response = self.client.post(url, {'remove-place': place_relation.pk})

        self.assertRedirects(response, url)
        self.assertFalse(ManifestationPlace.objects.filter(pk=place_relation.pk).exists())
