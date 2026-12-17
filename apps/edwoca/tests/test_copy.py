from django.test import TestCase
from django.utils.translation import gettext as _
from dmad_on_django.models import Corporation, Person, Period, Place
from dmrism.models import (
    Annotation,
    AnnotationHandwriting,
    ItemDigitalCopy,
    ItemHandwriting,
    ItemSignature,
    Library,
    ManifestationPersonDedication,
    ManifestationCorporationDedication,
    ManifestationPlace,
    ManifestationTitle,
    ManifestationTitleHandwriting,
    PersonProvenanceStation,
    Publication,
    PublicationPlace,
    RelatedExpression,
    RelatedManifestation,
)

from ..models import Item, Manifestation, ItemModification, ModificationHandwriting
from bib.models import ZotItem
from edwoca.models import Letter


class ManifestationCopyTest(TestCase):

    def setUp(self):
        self.publisher = Corporation.objects.create(interim_designator='Publisher')
        self.stitcher = Corporation.objects.create(interim_designator='Stitcher')
        self.writer = Person.objects.create(interim_designator='Writer')
        self.owner = Person.objects.create(interim_designator='Owner')
        self.dedicatee = Person.objects.create(interim_designator='Dedicatee')
        self.dedication_corporation = Corporation.objects.create(
            interim_designator='Dedication Corporation'
        )
        self.place = Place.objects.create(interim_designator='Place')
        self.other_place = Place.objects.create(interim_designator='Other Place')

        self.period = Period.objects.create(
            display='1820',
            not_before=None,
            not_after=None,
            assumed=True,
            inferred=True,
        )
        self.period.not_before = self.period.not_after = None
        self.original = Manifestation.objects.create(
            source_title='Original title',
            source_type=Manifestation.SourceType.PRINT,
            plate_number='123',
            print_type=Manifestation.PrintType.PLATE_PRINT,
            state=Manifestation.State.INCOMPLETE,
            language='DE',
            title_page='Title page text',
            watermark='Watermark',
            watermark_url='https://example.org/watermark',
            date_diplomatic='1820',
            rism_id='RISM-1',
            is_collection=True,
            private_head_comment='head',
            private_relations_comment='relations',
            private_title_comment='title',
            private_history_comment='history',
            private_dedication_comment='dedication',
            private_print_comment='print',
            taken_information='taken',
            score=True,
            part=True,
            choir_score=True,
            piano_reduction=True,
            particell=True,
            specific_figure=True,
            print_extent='12 pages',
            stitcher=self.stitcher,
            period=self.period,
        )
        self.original.bib.add(ZotItem.objects.create(zot_key='bib-1'))

        self.relation = RelatedExpression.objects.create(
            manifestation=self.original,
            working_title='Working title',
        )
        self.related_from = Manifestation.objects.create(source_title='Related from')
        self.related_to = Manifestation.objects.create(source_title='Related to')
        RelatedManifestation.objects.create(
            source_manifestation=self.original,
            target_manifestation=self.related_to,
            label=RelatedManifestation.Label.RELATED,
            comment='outgoing',
            order=1,
        )
        RelatedManifestation.objects.create(
            source_manifestation=self.related_to,
            target_manifestation=self.original,
            label=RelatedManifestation.Label.STITCH_TEMPLATE,
            comment='incoming',
            order=2,
        )
        ManifestationPlace.objects.create(
            manifestation=self.original,
            place=self.place,
            inferred=True,
            assumed=True,
        )

        self.publication = Publication.objects.create(
            manifestation=self.original,
            publisher=self.publisher,
        )
        PublicationPlace.objects.create(
            publication=self.publication,
            place=self.place,
            inferred=True,
            assumed=True,
        )

        self.title = ManifestationTitle.objects.create(
            manifestation=self.original,
            title='Diplomatic title',
            title_type='TP',
        )
        ManifestationTitleHandwriting.objects.create(
            manifestation_title=self.title,
            writer=self.writer,
            medium='ink',
            dubious_writer=True,
        )

        self.person_dedication_period = Period.objects.create(display='1821')
        self.person_dedication = ManifestationPersonDedication.objects.create(
            manifestation=self.original,
            period=self.person_dedication_period,
            place=self.place,
            diplomatic_dedication='Dear friend',
        )
        self.person_dedication.dedicatee.add(self.dedicatee)

        self.corporation_dedication_period = Period.objects.create(display='1822')
        self.corporation_dedication = ManifestationCorporationDedication.objects.create(
            manifestation=self.original,
            period=self.corporation_dedication_period,
            place=self.other_place,
            diplomatic_dedication='Dear publisher',
        )
        self.corporation_dedication.dedicatee.add(self.dedication_corporation)

        self.letter = Letter.objects.create()
        self.letter.manifestation.add(self.original)

    def test_scalar_fields_and_flags_are_copied(self):
        copy = self.original.get_copy()

        self.assertNotEqual(copy.pk, self.original.pk)
        self.assertEqual(copy.source_title, self.original.source_title)
        self.assertEqual(copy.source_type, self.original.source_type)
        self.assertEqual(copy.plate_number, self.original.plate_number)
        self.assertEqual(copy.print_type, self.original.print_type)
        self.assertEqual(copy.state, self.original.state)
        self.assertEqual(copy.language, self.original.language)
        self.assertEqual(copy.title_page, self.original.title_page)
        self.assertEqual(copy.watermark, self.original.watermark)
        self.assertEqual(copy.watermark_url, self.original.watermark_url)
        self.assertEqual(copy.date_diplomatic, self.original.date_diplomatic)
        self.assertEqual(copy.rism_id, self.original.rism_id)
        self.assertTrue(copy.rism_id_unaligned)
        self.assertEqual(copy.private_head_comment, self.original.private_head_comment)
        self.assertEqual(copy.private_relations_comment, self.original.private_relations_comment)
        self.assertEqual(copy.private_title_comment, self.original.private_title_comment)
        self.assertEqual(copy.private_history_comment, self.original.private_history_comment)
        self.assertEqual(copy.private_dedication_comment, self.original.private_dedication_comment)
        self.assertEqual(copy.private_print_comment, self.original.private_print_comment)
        self.assertEqual(copy.taken_information, self.original.taken_information)
        self.assertEqual(copy.print_extent, self.original.print_extent)
        self.assertEqual(copy.stitcher, self.stitcher)
        self.assertTrue(copy.score)
        self.assertTrue(copy.part)
        self.assertTrue(copy.choir_score)
        self.assertTrue(copy.piano_reduction)
        self.assertTrue(copy.particell)
        self.assertTrue(copy.specific_figure)
        self.assertTrue(copy.is_collection)

    def test_period_is_deep_copied_and_isolated(self):
        copy = self.original.get_copy()

        self.assertIsNotNone(copy.period)
        self.assertNotEqual(copy.period.pk, self.period.pk)
        self.assertEqual(copy.period.display, self.period.display)
        self.assertTrue(copy.period.assumed)
        self.assertTrue(copy.period.inferred)

        copy.period.display = 'changed'
        copy.period.save()
        self.period.refresh_from_db()
        self.assertEqual(self.period.display, '1820')

    def test_expression_relations_are_copied_with_copy_prefix(self):
        copy = self.original.get_copy()

        copied_relations = list(copy.expression_relations.all())
        self.assertEqual(len(copied_relations), 1)
        self.assertEqual(
            copied_relations[0].working_title,
            f'{_("copy of")} Working title',
        )
        self.assertTrue(self.original.expression_relations.filter(pk=self.relation.pk).exists())
        self.assertNotEqual(copied_relations[0].pk, self.relation.pk)

    def test_places_bib_and_letters_are_copied(self):
        copy = self.original.get_copy()

        self.assertIn(self.place, copy.places.all())
        self.assertNotIn(self.other_place, copy.places.all())
        self.assertEqual(
            ManifestationPlace.objects.get(manifestation=copy, place=self.place).inferred,
            True,
        )
        self.assertIn(ZotItem.objects.get(zot_key='bib-1'), copy.bib.all())
        self.assertIn(copy, self.letter.manifestation.all())
        self.assertIn(self.original, self.letter.manifestation.all())

    def test_publications_are_copied_with_places(self):
        copy = self.original.get_copy()

        copied_publication = copy.publications.get()
        self.assertNotEqual(copied_publication.pk, self.publication.pk)
        self.assertEqual(copied_publication.publisher, self.publisher)
        copied_place = copied_publication.place_relations.get()
        self.assertEqual(copied_place.place, self.place)
        self.assertTrue(copied_place.inferred)
        self.assertTrue(copied_place.assumed)
        self.assertNotEqual(copied_place.pk, self.publication.place_relations.get().pk)

    def test_titles_and_handwritings_are_copied(self):
        copy = self.original.get_copy()

        copied_title = copy.titles.get()
        self.assertNotEqual(copied_title.pk, self.title.pk)
        self.assertEqual(copied_title.title, self.title.title)
        self.assertEqual(copied_title.title_type, self.title.title_type)
        copied_handwriting = copied_title.handwritings.get()
        self.assertEqual(copied_handwriting.writer, self.writer)
        self.assertEqual(copied_handwriting.medium, 'ink')
        self.assertTrue(copied_handwriting.dubious_writer)
        self.assertNotEqual(
            copied_handwriting.pk,
            self.title.handwritings.get().pk,
        )

    def test_related_manifestations_are_copied_in_both_directions(self):
        copy = self.original.get_copy()

        outgoing = copy.source_manifestation_of.get()
        self.assertEqual(outgoing.source_manifestation, copy)
        self.assertEqual(outgoing.target_manifestation, self.related_to)
        self.assertEqual(outgoing.comment, 'outgoing')
        self.assertEqual(outgoing.order, 1)

        incoming = copy.target_manifestation_of.get()
        self.assertEqual(incoming.source_manifestation, self.related_to)
        self.assertEqual(incoming.target_manifestation, copy)
        self.assertEqual(incoming.comment, 'incoming')
        self.assertEqual(incoming.order, 2)

    def test_person_dedication_is_copied_with_own_period_and_dedicatee(self):
        copy = self.original.get_copy()

        copied = copy.manifestation_person_dedications.get()
        self.assertNotEqual(copied.pk, self.person_dedication.pk)
        self.assertEqual(copied.diplomatic_dedication, 'Dear friend')
        self.assertEqual(copied.place, self.place)
        self.assertEqual(list(copied.dedicatee.all()), [self.dedicatee])
        self.assertNotEqual(copied.period.pk, self.person_dedication_period.pk)
        self.assertEqual(copied.period.display, '1821')

        copied.period.display = 'changed'
        copied.period.save()
        self.person_dedication_period.refresh_from_db()
        self.assertEqual(self.person_dedication_period.display, '1821')

    def test_corporation_dedication_is_copied_with_own_period_and_dedicatee(self):
        copy = self.original.get_copy()

        copied = copy.manifestation_corporation_dedications.get()
        self.assertNotEqual(copied.pk, self.corporation_dedication.pk)
        self.assertEqual(copied.diplomatic_dedication, 'Dear publisher')
        self.assertEqual(copied.place, self.other_place)
        self.assertEqual(copied.dedicatee.get(), self.dedication_corporation)
        self.assertNotEqual(copied.period.pk, self.corporation_dedication_period.pk)
        self.assertEqual(copied.period.display, '1822')

    def test_singleton_without_item_can_be_copied(self):
        singleton = Manifestation.objects.create(is_singleton=True)

        copy = singleton.get_copy()

        self.assertNotEqual(copy.pk, singleton.pk)
        self.assertTrue(copy.is_singleton)
        self.assertEqual(copy.items.count(), 0)


class SingletonItemCopyTest(TestCase):

    def setUp(self):
        self.library = Library.objects.create(siglum='D-WR', name='Weimar')
        self.writer = Person.objects.create(interim_designator='Writer')
        self.owner = Person.objects.create(interim_designator='Owner')
        self.period = Period.objects.create(display='1840')
        self.manifestation = Manifestation.objects.create(
            is_singleton=True,
            source_type=Manifestation.SourceType.MODIFIED_PRINT,
        )
        self.item = Item.objects.create(
            manifestation=self.manifestation,
            source_type=Item.SourceType.MODIFIED_PRINT,
            extent='4 pages',
            measure='21 cm',
            taken_information='taken',
            public_provenance_comment='public',
            private_manuscript_comment='manuscript',
            private_dedication_comment='dedication',
            private_provenance_comment='provenance',
            album_page=True,
            performance_material=True,
            correction_sheet=True,
            stitch_template=True,
            dedication_item=True,
            rism_id='ITEM-1',
        )
        ItemSignature.objects.create(
            item=self.item,
            library=self.library,
            signature='A 1',
            status=ItemSignature.Status.CURRENT,
        )
        ItemDigitalCopy.objects.create(
            item=self.item,
            url='https://example.org/digitized',
            link_type=ItemDigitalCopy.LinkType.IIIF_MANIFEST,
        )
        provenance_period = Period.objects.create(display='1850')
        station = PersonProvenanceStation.objects.create(
            item=self.item,
            period=provenance_period,
        )
        station.owner.add(self.owner)
        modification_period = Period.objects.create(display='1860')
        modification = ItemModification.objects.create(
            item=self.item,
            period=modification_period,
            note='correction',
            is_correction=True,
        )
        ModificationHandwriting.objects.create(
            modification=modification,
            writer=self.writer,
            medium='pencil',
            dubious_writer=True,
        )
        ItemHandwriting.objects.create(
            item=self.item,
            writer=self.writer,
            medium='ink',
        )
        annotation = Annotation.objects.create(item=self.item, is_correction=True)
        AnnotationHandwriting.objects.create(annotation=annotation, writer=self.writer)

    def test_item_scalar_fields_are_copied(self):
        copy = self.manifestation.get_copy()

        copied_item = copy.items.get()
        self.assertNotEqual(copied_item.pk, self.item.pk)
        self.assertEqual(copied_item.manifestation, copy)
        self.assertEqual(copied_item.source_type, self.item.source_type)
        self.assertEqual(copied_item.extent, self.item.extent)
        self.assertEqual(copied_item.measure, self.item.measure)
        self.assertEqual(copied_item.taken_information, self.item.taken_information)
        self.assertEqual(copied_item.public_provenance_comment, self.item.public_provenance_comment)
        self.assertEqual(copied_item.private_manuscript_comment, self.item.private_manuscript_comment)
        self.assertEqual(copied_item.private_dedication_comment, self.item.private_dedication_comment)
        self.assertEqual(copied_item.private_provenance_comment, self.item.private_provenance_comment)
        self.assertEqual(copied_item.rism_id, self.item.rism_id)
        self.assertTrue(copied_item.album_page)
        self.assertTrue(copied_item.performance_material)
        self.assertTrue(copied_item.correction_sheet)
        self.assertTrue(copied_item.stitch_template)
        self.assertTrue(copied_item.dedication_item)
        self.assertEqual(self.manifestation.items.count(), 1)

    def test_item_signatures_and_digital_copies_are_copied(self):
        copy = self.manifestation.get_copy()
        copied_item = copy.items.get()

        copied_signature = copied_item.signatures.get()
        self.assertNotEqual(copied_signature.pk, self.item.signatures.get().pk)
        self.assertEqual(copied_signature.signature, 'A 1')
        self.assertEqual(copied_signature.library, self.library)
        self.assertEqual(copied_signature.status, ItemSignature.Status.CURRENT)

        copied_digital = copied_item.digital_copies.get()
        self.assertNotEqual(copied_digital.pk, self.item.digital_copies.get().pk)
        self.assertEqual(copied_digital.url, 'https://example.org/digitized')
        self.assertEqual(copied_digital.link_type, ItemDigitalCopy.LinkType.IIIF_MANIFEST)

    def test_provenance_modification_and_handwritings_are_copied(self):
        copy = self.manifestation.get_copy()
        copied_item = copy.items.get()

        copied_station = copied_item.person_provenance_stations.get()
        self.assertNotEqual(copied_station.pk, self.item.person_provenance_stations.get().pk)
        self.assertEqual(list(copied_station.owner.all()), [self.owner])
        self.assertEqual(copied_station.period.display, '1850')
        self.assertNotEqual(
            copied_station.period.pk,
            self.item.person_provenance_stations.get().period.pk,
        )

        copied_modification = copied_item.modifications.get()
        self.assertNotEqual(copied_modification.pk, self.item.modifications.get().pk)
        self.assertEqual(copied_modification.note, 'correction')
        self.assertTrue(copied_modification.is_correction)
        self.assertNotEqual(
            copied_modification.period.pk,
            self.item.modifications.get().period.pk,
        )
        copied_handwriting = copied_modification.handwritings.get()
        self.assertEqual(copied_handwriting.writer, self.writer)
        self.assertEqual(copied_handwriting.medium, 'pencil')
        self.assertTrue(copied_handwriting.dubious_writer)

        copied_item_handwriting = copied_item.handwritings.get()
        self.assertEqual(copied_item_handwriting.writer, self.writer)
        self.assertEqual(copied_item_handwriting.medium, 'ink')
        self.assertNotEqual(
            copied_item_handwriting.pk,
            self.item.handwritings.get().pk,
        )

    def test_annotations_are_not_shared_with_copy(self):
        copy = self.manifestation.get_copy()
        copied_item = copy.items.get()

        self.assertEqual(copied_item.annotations.count(), 0)
        self.assertEqual(self.item.annotations.count(), 1)


class ItemCopyTest(TestCase):

    def test_item_copy_creates_new_nested_objects_and_keeps_original(self):
        library = Library.objects.create(siglum='D-LE', name='Leipzig')
        original_manifestation = Manifestation.objects.create(is_singleton=True)
        copy_manifestation = Manifestation.objects.create(is_singleton=True)
        item = Item.objects.create(
            manifestation=original_manifestation,
            source_type=Item.SourceType.PROOF_COPY,
            extent='2 pages',
            album_page=True,
            performance_material=True,
            correction_sheet=True,
            stitch_template=True,
            dedication_item=True,
        )
        ItemSignature.objects.create(
            item=item,
            library=library,
            signature='B 2',
            status=ItemSignature.Status.FORMER,
        )
        ItemDigitalCopy.objects.create(
            item=item,
            url='https://example.org/iiif',
            link_type=ItemDigitalCopy.LinkType.IIIF_MANIFEST,
        )

        copied = item.get_copy(copy_manifestation)

        self.assertNotEqual(copied.pk, item.pk)
        self.assertEqual(copied.manifestation, copy_manifestation)
        self.assertEqual(copied.source_type, item.source_type)
        self.assertEqual(copied.extent, item.extent)
        self.assertTrue(copied.album_page)
        self.assertTrue(copied.performance_material)
        self.assertTrue(copied.correction_sheet)
        self.assertTrue(copied.stitch_template)
        self.assertTrue(copied.dedication_item)
        self.assertEqual(copied.signatures.get().signature, 'B 2')
        self.assertEqual(copied.signatures.get().status, ItemSignature.Status.FORMER)
        self.assertEqual(copied.digital_copies.get().url, 'https://example.org/iiif')
        self.assertNotEqual(copied.signatures.get().pk, item.signatures.get().pk)
        self.assertNotEqual(copied.digital_copies.get().pk, item.digital_copies.get().pk)
        self.assertEqual(original_manifestation.items.count(), 1)
        self.assertEqual(item.signatures.count(), 1)
