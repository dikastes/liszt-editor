from django.test import TestCase
from django.urls import reverse
from dmad_on_django.models import (
    Corporation,
    Person,
    Place,
    Status,
    SubjectTerm,
    SubjectTermName,
    Work as DmadWork,
)
from dmad_on_django.registry import get_links
from dmrism.models import (
    Annotation,
    AnnotationHandwriting,
    ItemHandwriting,
    ItemPersonDedication,
    ItemCorporationDedication,
    ItemPlace,
    ItemSignature,
    Library,
    ManifestationPlace,
    ManifestationTitle,
    ManifestationTitleHandwriting,
    PersonProvenanceStation,
    Publication,
    PublicationPlace,
    CorporationProvenanceStation,
    ManifestationPersonDedication,
    ManifestationCorporationDedication,
)

from .. import relations
from ..models import (
    Expression,
    Item,
    Letter,
    Manifestation,
    ReceiverCorporation,
    ReceiverPerson,
    ReceiverPlace,
    SenderCorporation,
    SenderPerson,
    SenderPlace,
    Work,
)
from ..reverse_links import RELATIONS


class ReverseRelationQuerySetCoverageTest(TestCase):

    def setUp(self):
        self.corporation = Corporation.objects.create(interim_designator='Corp')
        self.person = Person.objects.create(interim_designator='Person')
        self.place = Place.objects.create(interim_designator='Place')
        self.subject_term = SubjectTerm.objects.create(interim_designator='Term')
        SubjectTermName.objects.create(
            subject_term=self.subject_term,
            name='Term',
            status=Status.PRIMARY,
        )
        self.dmad_work = DmadWork.objects.create(
            interim_designator='Dmad Work',
            category=DmadWork.Category.MUSIC,
        )

        self.manifestation = Manifestation.objects.create(
            stitcher=self.corporation,
        )
        self.item = Item.objects.create(manifestation=self.manifestation)
        self.letter = Letter.objects.create()
        self.work = Work.objects.create(place_of_creation=self.place)
        self.expression = Expression.objects.create(work=self.work)

        # Corporation
        publication = Publication.objects.create(
            manifestation=self.manifestation,
            publisher=self.corporation,
        )
        PublicationPlace.objects.create(publication=publication, place=self.place)
        library = Library.objects.create(siglum='D-TEST', corporation=self.corporation)
        ItemSignature.objects.create(
            item=self.item,
            library=library,
            signature='A 1',
            status=ItemSignature.Status.CURRENT,
        )
        CorporationProvenanceStation.objects.create(
            item=self.item,
            owner=self.corporation,
        )
        SenderCorporation.objects.create(
            letter=self.letter,
            corporation=self.corporation,
        )
        ReceiverCorporation.objects.create(
            letter=self.letter,
            corporation=self.corporation,
        )

        # Person
        station = PersonProvenanceStation.objects.create(item=self.item)
        station.owner.add(self.person)
        ItemHandwriting.objects.create(item=self.item, writer=self.person)
        annotation = Annotation.objects.create(item=self.item)
        AnnotationHandwriting.objects.create(annotation=annotation, writer=self.person)
        title = ManifestationTitle.objects.create(manifestation=self.manifestation)
        ManifestationTitleHandwriting.objects.create(
            manifestation_title=title,
            writer=self.person,
        )
        SenderPerson.objects.create(letter=self.letter, person=self.person)
        ReceiverPerson.objects.create(letter=self.letter, person=self.person)

        # Place
        ItemPersonDedication.objects.create(item=self.item, place=self.place)
        ItemCorporationDedication.objects.create(item=self.item, place=self.place)
        ManifestationPersonDedication.objects.create(
            manifestation=self.manifestation,
            place=self.place,
        )
        ManifestationCorporationDedication.objects.create(
            manifestation=self.manifestation,
            place=self.place,
        )
        ItemPlace.objects.create(item=self.item, place=self.place)
        ManifestationPlace.objects.create(
            manifestation=self.manifestation,
            place=self.place,
        )
        SenderPlace.objects.create(letter=self.letter, place=self.place)
        ReceiverPlace.objects.create(letter=self.letter, place=self.place)

        # References
        self.work.reference_corporations.add(self.corporation)
        self.work.reference_persons.add(self.person)
        self.work.reference_places.add(self.place)
        self.work.reference_subject_terms.add(self.subject_term)
        self.work.reference_works.add(self.dmad_work)

        self.expression.reference_corporations.add(self.corporation)
        self.expression.reference_persons.add(self.person)
        self.expression.reference_places.add(self.place)
        self.expression.reference_subject_terms.add(self.subject_term)
        self.expression.reference_works.add(self.dmad_work)

    def test_all_relation_querysets_return_expected_objects(self):
        cases = [
            (self.corporation, relations.corporation_stitched_manifestations, self.manifestation),
            (self.corporation, relations.corporation_published_manifestations, self.manifestation),
            (self.corporation, relations.corporation_library_items, self.item),
            (self.corporation, relations.corporation_provenance_items, self.item),
            (self.corporation, relations.corporation_letters_sent, self.letter),
            (self.corporation, relations.corporation_letters_received, self.letter),
            (self.corporation, relations.corporation_referencing_works, self.work),
            (self.corporation, relations.corporation_referencing_expressions, self.expression),
            (self.person, relations.person_provenance_items, self.item),
            (self.person, relations.person_item_handwritings, self.item),
            (self.person, relations.person_annotation_handwritings, self.item),
            (self.person, relations.person_manifestation_title_handwritings, self.manifestation),
            (self.person, relations.person_letters_sent, self.letter),
            (self.person, relations.person_letters_received, self.letter),
            (self.person, relations.person_referencing_works, self.work),
            (self.person, relations.person_referencing_expressions, self.expression),
            (self.place, relations.place_published_manifestations, self.manifestation),
            (self.place, relations.place_item_person_dedications, self.item),
            (self.place, relations.place_item_corporation_dedications, self.item),
            (self.place, relations.place_manifestation_person_dedications, self.manifestation),
            (self.place, relations.place_manifestation_corporation_dedications, self.manifestation),
            (self.place, relations.place_item_places, self.item),
            (self.place, relations.place_manifestation_places, self.manifestation),
            (self.place, relations.place_letters_sent, self.letter),
            (self.place, relations.place_letters_received, self.letter),
            (self.place, relations.place_works, self.work),
            (self.place, relations.place_referencing_works, self.work),
            (self.place, relations.place_referencing_expressions, self.expression),
            (self.subject_term, relations.subject_term_referencing_works, self.work),
            (self.subject_term, relations.subject_term_referencing_expressions, self.expression),
            (self.dmad_work, relations.work_referencing_works, self.work),
            (self.dmad_work, relations.work_referencing_expressions, self.expression),
        ]

        for obj, function, expected in cases:
            with self.subTest(function=function.__name__):
                queryset = function(obj)
                self.assertEqual(set(queryset), {expected})

    def test_every_registered_reverse_link_has_matching_list_view_and_count(self):
        objects = [
            self.corporation,
            self.person,
            self.place,
            self.subject_term,
            self.dmad_work,
        ]

        for model, key, url_name, label, queryset_func, order in RELATIONS:
            for obj in objects:
                if not isinstance(obj, model):
                    continue
                with self.subTest(key=key, url_name=url_name):
                    links_by_url = {link.url: link for link in get_links(obj)}
                    url = reverse(f'edwoca:{url_name}', kwargs={'pk': obj.pk})
                    self.assertIn(url, links_by_url)
                    queryset = queryset_func(obj)
                    self.assertEqual(
                        links_by_url[url].count,
                        queryset.distinct().count(),
                    )
                    response = self.client.get(url)
                    self.assertEqual(response.status_code, 200)
                    self.assertEqual(
                        len(response.context['object_list']),
                        queryset.distinct().count(),
                    )

    def test_delete_is_blocked_for_every_model_with_reverse_links(self):
        objects = [
            (self.corporation, 'dmad_on_django:corporation_delete'),
            (self.person, 'dmad_on_django:person_delete'),
            (self.place, 'dmad_on_django:place_delete'),
            (self.subject_term, 'dmad_on_django:subject_term_delete'),
            (self.dmad_work, 'dmad_on_django:work_delete'),
        ]

        for obj, url_name in objects:
            with self.subTest(url_name=url_name):
                url = reverse(url_name, kwargs={'pk': obj.pk})
                response = self.client.post(url)
                self.assertRedirects(response, obj.get_absolute_url())
                self.assertTrue(
                    obj.__class__.objects.filter(pk=obj.pk).exists()
                )

    def test_delete_is_allowed_for_models_without_reverse_links(self):
        objects = [
            (Corporation.objects.create(interim_designator='Empty Corp'), 'dmad_on_django:corporation_delete'),
            (Person.objects.create(interim_designator='Empty Person'), 'dmad_on_django:person_delete'),
            (Place.objects.create(interim_designator='Empty Place'), 'dmad_on_django:place_delete'),
            (SubjectTerm.objects.create(interim_designator='Empty Term'), 'dmad_on_django:subject_term_delete'),
            (
                DmadWork.objects.create(interim_designator='Empty Work'),
                'dmad_on_django:work_delete',
            ),
        ]
        subject_term = objects[3][0]
        SubjectTermName.objects.create(
            subject_term=subject_term,
            name='Empty Term',
            status=Status.PRIMARY,
        )

        for obj, url_name in objects:
            with self.subTest(url_name=url_name):
                url = reverse(url_name, kwargs={'pk': obj.pk})
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)

    def test_reverse_link_count_matches_distinct_results(self):
        Publication.objects.create(
            manifestation=self.manifestation,
            publisher=self.corporation,
        )
        Publication.objects.create(
            manifestation=self.manifestation,
            publisher=self.corporation,
        )

        url = reverse(
            'edwoca:corporation_published_manifestations',
            kwargs={'pk': self.corporation.pk},
        )
        link = next(
            link for link in get_links(self.corporation)
            if link.url == url
        )

        self.assertEqual(link.count, 1)
