from django.conf import settings
from django.db import models
from django.db.models import Q, UniqueConstraint
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from dmad_on_django.models import Status, Language, Person, Corporation, Place, Period
from dmrism.models import WemiBaseClass, TitleTypes, Library, ItemSignature, BaseHandwriting, ItemHandwriting, ManifestationTitle, ManifestationTitleHandwriting, ItemDigitalCopy, BaseDigitalCopy, BaseSignature, Publication, ItemHandwriting, RelatedManifestation, ManifestationPersonDedication, ManifestationCorporationDedication, PersonProvenanceStation, CorporationProvenanceStation, ManifestationPlace, PublicationPlace, RelatedExpression, Annotation, AnnotationHandwriting, ItemPlace
from dmrism.models import Manifestation as DmRismManifestation
from dmrism.models import ManifestationTitle as DmRismManifestationTitle
from dmrism.models import Item as DmRismItem
from haystack.query import SearchQuerySet, SQ
from re import compile, split


class Tag(models.Model):
    tag_label = models.CharField(
            max_length = 50,
            null = True,
            blank = True,
            verbose_name = _('tag label')
        )
    works = models.ManyToManyField(
            'Work',
            related_name = 'tags'
        )
    expressions = models.ManyToManyField(
            'Expression',
            related_name = 'tags'
        )
    manifestations = models.ManyToManyField(
            'Manifestation',
            related_name = 'tags'
        )
    items = models.ManyToManyField(
            'Item',
            related_name = 'tags'
        )

    def __str__(self):
        return self.tag_label

    def get_absolute_url(self):
        return reverse('edwoca:tag_update', kwargs={'pk': self.pk})


class BaseForeignCatalogNumber(models.Model):
    class Meta:
        abstract = True

    class Catalogs(models.TextChoices):
        RAABE = 'R', _('Raabe')
        SEARLE = 'S', _('Searle')
        MUELLER_ECKHARDT = 'ME', _('Mueller/Eckhardt')

    catalog = models.CharField(
        max_length = 2,
        choices = Catalogs,
        default = Catalogs.RAABE
    )
    number = models.CharField(
        max_length = 20,
        null = True,
        blank = True
    )


class EdwocaUpdateUrlMixin:
    def get_absolute_url(self):
        model = self.__class__.__name__.lower()
        if model == 'item' and self.manifestation.is_singleton:
            return reverse('edwoca:manifestation_detail', kwargs={'pk': self.manifestation.id})
        return reverse(f'edwoca:{model}_detail', kwargs={'pk': self.id})


class Manifestation(EdwocaUpdateUrlMixin, DmRismManifestation):
    RISM_ID_KEY = 'RISM ID no.'
    CURRENT_SIGNATURE_KEY = 'Signatur, neu'

    class Meta:
        proxy = True

    @property
    def title_prefix(self):
        return self.render_title_prefix()

    @property
    def title_body(self):
        return self.render_title_body()

    @property
    def title_suffix(self):
        return self.render_title_suffix()

    @property
    def collection_parts(self):
        return Manifestation.objects.filter(part_of = self)

    @property
    def collection_components(self):
        return Manifestation.objects.filter(component_of = self)

    @property
    def part_of(self):
        if (candidates := Manifestation.objects.filter(pk = self.part_of_id)):
            return candidates.first()

    @property
    def component_of(self):
        if (candidates := Manifestation.objects.filter(pk = self.component_of_id)):
            return candidates.first()

    @component_of.setter
    def component_of(self, value):
        if value:
            self.component_of_id = value.pk
        else:
            self.component_of_id = None

    @part_of.setter
    def part_of(self, value):
        if value:
            self.part_of_id = value.pk
        else:
            self.part_of_id = None

    def extract_gnd_id(string):
        ID_PATTERN = '[0-9]\w{4,}-?\w? *]'
        id_pattern = compile(ID_PATTERN)
        match = id_pattern.search(string)
        if match:
            return string[match.start():match.end()].replace(']', '').strip()
        return None

    def extract_medium(medium_string):
        MEDIUM_PATTERN = '\([\w ,]+\)?'
        medium_pattern= compile(MEDIUM_PATTERN)
        match = medium_pattern.search(medium_string)
        if match:
            return medium_string[match.start():match.end()].\
                replace('(', '').\
                replace(')', '').\
                strip()

    def get_numeric_signature_part(self):
        numeric_pattern = compile('[0-9]{3,}')
        match = numeric_pattern.search(self.get_current_signature_normalized())
        if match:
            return match.group()
        return None

    def get_copy(self):
        period = None
        if self.period:
            period = Period.objects.create(
                    not_before = self.period.not_before,
                    not_after = self.period.not_after,
                    display = self.period.display,
                    time_mode = self.period.time_mode,
                    start_qualifier = self.period.start_qualifier,
                    end_qualifier = self.period.end_qualifier,
                    imprecision = self.period.imprecision
                )

        copy_of = _('copy of')
        copy = Manifestation.objects.create(
            source_title = self.source_title,
            rism_id_unaligned = True,
            rism_id = self.rism_id,
            period = period,
            manifestation_form = self.manifestation_form,
            source_type = self.source_type,
            print_type = self.print_type,
            state = self.state,
            language = self.language,
            plate_number = self.plate_number,
            title_page = self.title_page,
            watermark = self.watermark,
            watermark_url = self.watermark_url,
            is_singleton = self.is_singleton,
            raw_data = self.raw_data,
            date_diplomatic = self.date_diplomatic,
            taken_information = self.taken_information,
            stitcher = self.stitcher,
            specific_figure = self.specific_figure,
            choir_score = self.choir_score,
            piano_reduction = self.piano_reduction,
            particell = self.particell,
            score = self.score,
            part = self.part,
            print_extent = self.print_extent,
            private_head_comment = self.private_head_comment,
            private_relations_comment = self.private_relations_comment,
            private_title_comment = self.private_title_comment,
            private_history_comment = self.private_history_comment,
            private_dedication_comment = self.private_dedication_comment,
            private_print_comment = self.private_print_comment
        )
        copy.save()

        for expression_relation in self.expression_relations.all():
            RelatedExpression.objects.create(
                    manifestation = copy,
                    working_title = f'{copy_of} {expression_relation.working_title}'
                )
        #copy.places.set(self.places.all())

        copy.bib.set(self.bib.all())
        copy.letters.set(self.letters.all())

        for place in self.places.all():
            place_copy = ManifestationPlace.objects.create(
                    place = place,
                    manifestation = copy
                )

        if self.is_singleton or self.source_type == Manifestation.SourceType.MODIFIED_PRINT:
            # most of this logic should move to the item copy function
            single_item = self.items.first()
            single_item_copy = single_item.get_copy(copy)
            copy.items.set([single_item_copy])
            for pps in single_item.person_provenance_stations.all():
                period = None
                if pps.period:
                    period = Period.objects.create(
                            not_before = pps.period.not_before,
                            not_after = pps.period.not_after,
                            assumed = pps.period.assumed,
                            inferred = pps.period.inferred
                        )
                pps_copy = PersonProvenanceStation.objects.create(
                        item = single_item_copy,
                        period = period
                    )
                pps_copy.owner.set(pps.owner.all())
                pps_copy.bib.set(pps.bib.all())
                pps_copy.save()

            for cps in single_item.corporation_provenance_stations.all():
                period = None
                if cps.period:
                    period = Period.objects.create(
                            not_before = cps.period.not_before,
                            not_after = cps.period.not_after,
                            assumed = cps.period.assumed,
                            inferred = cps.period.inferred
                        )
                cps_copy = CorporationProvenanceStation.objects.create(
                        item = single_item_copy,
                        owner = cps.owner,
                        period = period
                    )
                cps_copy.bib.set(cps.bib.all())
                cps_copy.save()

            for modification in single_item.modifications.all():
                if modification.period:
                    period = Period.objects.create(
                            not_before = modification.period.not_before,
                            not_after = modification.period.not_after,
                            assumed = modification.period.assumed,
                            inferred = modification.period.inferred
                        )
                modification_copy = ItemModification.objects.create(
                        item = single_item_copy,
                        note = modification.note,
                        related_work = modification.related_work,
                        related_expression = modification.related_expression
                    )
                for handwriting in modification.handwritings.all():
                    ModificationHandwriting.objects.create(
                            modification = modification_copy,
                            writer = handwriting.writer,
                            medium = handwriting.medium,
                            dubious_writer = handwriting.dubious_writer
                        )

            for handwriting in single_item.handwritings.all():
                ItemHandwriting.objects.create(
                        item = single_item_copy,
                        writer = handwriting.writer,
                        medium = handwriting.medium,
                        dubious_writer = handwriting.dubious_writer
                )

        for publication in self.publications.all():
            publication_copy = Publication.objects.create(
                    manifestation = copy,
                    publisher = publication.publisher
                )
            for publication_place in publication.place_relations.all():
                PublicationPlace.objects.create(
                        place = publication_place.place,
                        publication = publication_copy,
                        inferred = publication_place.inferred,
                        assumed = publication_place.assumed
                    )

        for title in self.titles.all():
            title_copy = ManifestationTitle.objects.create(
                    title = title.title,
                    title_type = title.title_type,
                    manifestation = copy
                )
            for handwriting in title.handwritings.all():
                ManifestationTitleHandwriting.objects.create(
                        manifestation_title = title_copy,
                        writer = handwriting.writer,
                        medium = handwriting.medium,
                        dubious_writer = handwriting.dubious_writer
                    )

        for related_manifestation in self.target_manifestation_of.all():
            RelatedManifestation.objects.create(
                    source_manifestation = related_manifestation.source_manifestation,
                    target_manifestation = copy,
                    label = related_manifestation.label,
                    order = related_manifestation.order
                )

        for related_manifestation in self.source_manifestation_of.all():
            RelatedManifestation.objects.create(
                    source_manifestation = copy,
                    target_manifestation = related_manifestation.target_manifestation,
                    label = related_manifestation.label,
                    order = related_manifestation.order
                )

        for person_dedication in self.manifestation_person_dedications.all():
            period = Period.objects.create(
                    display = person_dedication.period.display,
                    not_before = person_dedication.period.not_before,
                    not_after = person_dedication.period.not_after,
                    assumed = person_dedication.period.assumed,
                    inferred = person_dedication.period.inferred
                    )
            mpd_copy = ManifestationPersonDedication.objects.create(
                    manifestation = copy,
                    period = period,
                    diplomatic_dedication = person_dedication.diplomatic_dedication,
                    place = person_dedication.place
                )
            mpd_copy.dedicatee.set(person_dedication.dedicatee.all())
            mpd_copy.save()

        for corporation_dedication in self.manifestation_corporation_dedications.all():
            period = Period.objects.create(
                    display = corporation_dedication.period.display,
                    not_before = corporation_dedication.period.not_before,
                    not_after = corporation_dedication.period.not_after,
                    assumed = corporation_dedication.period.assumed,
                    inferred = corporation_dedication.period.inferred
                    )
            ManifestationCorporationDedication.objects.create(
                    manifestation = copy,
                    period = period,
                    diplomatic_dedication = corporation_dedication.diplomatic_dedication,
                    place = corporation_dedication.place,
                    dedicatee = corporation_dedication.dedicatee
                )

        copy.save()

        return copy

    def parse_csv(self, raw_data, source_type, manifestation_form = None, function = None, singleton = True):
        SOURCE_TYPE_KEY = 'edwoca Druckzuordnung'
        IDENTIFICATION_KEY = 'WVZ-Nr.'
        INSTITUTION_KEY = 'Bestandeshaltende Institution'
        FORMER_SIGNATURE_KEY = 'Signatur, vormalig'
        TITLE_KEY = 'Titel (normiert, nach MGG)'

        EDITION_TYPE_KEY = 'Ausgabeform (Typ)'
        FUNCTION_KEY = 'Funktion'
        FORMER_TYPE_KEY = 'interne Sicherung vormaliger "Typ"-Einträge'
        OWNER_NOTE_KEY = 'Besitzvermerk (intern)'

        ENVELOPE_TITLE_KEY = 'Titelei Umschlag oder Titelblatt'
        ENVELOPE_TITLE_WRITER_KEY = 'Schreiber Titelei' # Schreiber Umschlag/Titelblatt Bezug zu O
        ENVELOPE_TITLE_MEDIUM_KEY = 'Autor Titelei (Liszt egh.)'
        ENVELOPE_TITLE_COMMENT_KEY = 'Kommentarfeld zu: Titel (der Quelle) Titelblatt | Umschlag'

        HEAD_TITLE_KEY = 'Kopftitel'
        HEAD_TITLE_WRITER_KEY = 'Schreiber Kopftitel' # Schreiber Umschlag/Titelblatt Bezug zu O
        HEAD_TITLE_MEDIUM_KEY = 'Autor Kopftitel (Liszt egh.)'
        HEAD_TITLE_COMMENT_KEY = 'Kommentarfeld zu: Titel (der Quelle) Notentext'

        TITLE_MANUAL_ADDITIONS_KEY ='Titel Umschlag und/oder Titelblatt (handschriftliche Zusätze)'
        HEAD_TITLE_MANUAL_ADDITIONS_KEY ='Kopftitel (handschriftliche Zusätze)'

        DEDICATION_KEY = 'Widmung (diplomatisch)'
        DEDICATION_COMMENT_KEY = 'Kommentar zur Widmung'

        MEDIUM_OF_PERFORMANCE_KEY = 'Besetzung (normiert)'
        TEMPO_KEY = 'Tempoangabe (normiert)'
        METRONOM_KEY = 'Metronomangabe'
        LANGUAGE_KEY = 'Sprachcode'
        TEXT_INCIPIT_KEY = 'Text-Incipit (diplomatisch)'

        LOCATION_KEY = 'GND-Nr. Ort'
        DIPLOMATIC_DATE_KEY = 'Datierung (diplomatisch)'
        MACHINE_READABLE_DATE_KEY = 'Datierung (maschinenlesbar)'
        DATE_COMMENT_KEY = 'Datierung Kommentar'

        RELATED_PRINT_PUBLISHER_KEY = 'Bezug zu Druck: Verlags-GND-Nr.'
        RELATED_PRINT_PLATE_NUMBER_KEY = 'Bezug zu Druck: Plattennr.'

        PUBLISHER_KEY = 'Verlags GND-Nr.'
        PUBLISHER_NAME = 'Verlag'
        PLATE_NUMBER_KEY = 'Plattennummer'
        STITCHER_KEY = 'Stecherei GND-Nr.'
        STITCHER_NAME = 'Stecherei'
        FIGURE_KEY = 'Abbildung (figurativ)'
        PRINT_TYPE_KEY = 'Drucktyp'
        PRICE_KEY = 'Preis'

        AUTOGRAPH_HANDWRITING_KEY = 'Schrift (Liszt egh.)'
        FOREIGN_HANDWRITING_KEY = 'Schrift (fremder Hand)'
        WRITING_KEY = 'Schreiber zu AB gehörig bitte mit Information in AC kombinieren'

        EXTENT_KEY = 'Umfang'
        PRINT_EXTENT_KEY = 'Druckumfang'
        MEASURE_KEY = 'Papiermaß'
        PHYSICAL_FEATURES_KEY = 'Beschreibung physischer Merkmale'
        CONTENT_KEY = 'Inhalt'

        TITLE_DIGITAL_COPY_KEY = 'Digitalisat Titelei'
        DIGITAL_COPY_KEY = 'Digitalisat'
        GIFT_KEY = 'Geschenkvermerk (handschriftlich) (diplomatisch)'

        DEDUCED_PLACE_NAME_KEY = 'Ort ermittelt (normiert)'
        DEDUCED_PLACE_ID_KEY = 'Ort ermittelt GND-Nr.'
        DEDUCED_DATE_KEY = 'Datierung ermittelt (maschinenlesbar)'

        MANUAL_PLACE_KEY = 'GND-Nr. Ort handschriftlich'

        PROVENANCE_KEY = 'Provenienz'
        PROVSTATION_SUFFIX = ' Station '

        MANIFESTATION_NOTES_KEY = 'Notizen zur Quelle (vormals "Beschreibung", bleibt intern)'
        MANIFESTATION_COMMENT_KEY = 'Kommentar zur Quelle (intern)'
        COMMENT_QUESTION_KEY = 'Kommentar intern / Fragen (interne Kommunikation)'
        FURTHER_INFORMATION_KEY = 'Weiterführende Informationen (Ausgaben, Permalinks etc.) (intern)'

        FIRST_EDITION_DATE_KEY = 'Datierung Erstauflage'
        COMMENT_FIRST_EDITION_DATE_KEY = 'Kommentar Datierung Erstauflage'

        WATERMARK_KEY = 'Wasserzeichen (intern)'

        USER_KEY = 'Bearbeiter'

        single_item = Item.objects.create(manifestation = self)
        self.is_singleton = True
        if not singleton:
            self.is_singleton = False
            single_item.is_template = True
            single_item.source_type = Item.SourceType.MODIFIED_PRINT


        self.manifestation_form = manifestation_form
        self.first_editor = raw_data[USER_KEY]
        single_item.first_editor = raw_data[USER_KEY]

        for function_option in [
                'album page',
                'performance material',
                'correction sheet',
                'stitch template',
                'dedication item'
                ]:
            if function and function in function_option:
                setattr(self, function_option, True)
            if FUNCTION_KEY in raw_data:
                if self.is_singleton:
                    if str(_(function_option)) in raw_data[FUNCTION_KEY]:
                        setattr(self, function_option.replace(' ', '_'), True)
                else:
                    if raw_data[FUNCTION_KEY] == 'Korrekturabzug':
                        self.manifestation_form = Manifestation.ManifestationForm.PROOF
                    if raw_data[FUNCTION_KEY] == 'Widmungsexemplar':
                        single_item.dedication_item = True

        taken_information = []
        if MANIFESTATION_NOTES_KEY in raw_data and (manifestation_notes := raw_data[MANIFESTATION_NOTES_KEY]):
            taken_information += [ 'Notizen zur Quelle: ' + manifestation_notes]
        if MANIFESTATION_COMMENT_KEY in raw_data and (manifestation_comment := raw_data[MANIFESTATION_COMMENT_KEY]):
            taken_information += [ 'Kommentar zur Quelle: ' + manifestation_comment]
        if COMMENT_QUESTION_KEY in raw_data and (comment_question := raw_data[COMMENT_QUESTION_KEY]):
            taken_information += [ 'Kommentar intern: ' + comment_question]
        if FURTHER_INFORMATION_KEY in raw_data and (further_information := raw_data[FURTHER_INFORMATION_KEY]):
            taken_information += [ 'Weiterführende Informationen: ' + further_information]
        if FORMER_TYPE_KEY in raw_data and (former_type := raw_data[FORMER_TYPE_KEY]):
            taken_information += [ 'Vormalige Typ-Einträge: ' + former_type ]
        if CONTENT_KEY in raw_data and (content := raw_data[CONTENT_KEY]):
            taken_information += [ 'Inhalt: ' + content ]

        self.taken_information = '\n'.join(taken_information)
        single_item.taken_information = self.taken_information

        fixed_persons = settings.EDWOCA_FIXED_PERSONS

        for person in fixed_persons:
            if (gnd_id := fixed_persons[person]):
                Person.fetch_or_get(gnd_id)
            else:
                if Person.objects.filter(interim_designator = person).count() == 0:
                    Person.objects.create(interim_designator = person)

        # add stitch template flag to manifestation?

        self.source_type = source_type
        source_type_toggle = ''
        if SOURCE_TYPE_KEY in raw_data and (source_type_from_table := raw_data[SOURCE_TYPE_KEY]):
            if source_type_from_table == 'mD':
                self.source_type = Manifestation.SourceType.MODIFIED_PRINT
                source_type_toggle = 'mD'
            if source_type_from_table == 'aD':
                self.source_type = Manifestation.SourceType.MODIFIED_PRINT
                single_item.source_type = Item.SourceType.ANNOTATED_PROOF_COPY
                source_type_toggle = 'aD'

        #self.titles.all().delete()

        private_head_comment = []
        if IDENTIFICATION_KEY in raw_data and (identification := raw_data[IDENTIFICATION_KEY]):
            private_head_comment += [ 'Identifikation: ' + identification ]
        if TEMPO_KEY in raw_data and (tempo := raw_data[TEMPO_KEY]):
            private_head_comment += [ 'Tempo: ' + tempo ]
        if LANGUAGE_KEY in raw_data and (language := raw_data[LANGUAGE_KEY]):
            private_head_comment += [ 'Sprache: ' + language ]
        if TEXT_INCIPIT_KEY in raw_data and (incipit := raw_data[TEXT_INCIPIT_KEY]):
            private_head_comment += [ 'Text-Incipit: ' + incipit ]
        if METRONOM_KEY in raw_data and (metronom := raw_data[METRONOM_KEY]):
            private_head_comment += [ 'Metronom: ' + metronom ]
        if MEDIUM_OF_PERFORMANCE_KEY in raw_data and (medium := raw_data[MEDIUM_OF_PERFORMANCE_KEY]):
            private_head_comment += [ 'Besetzung: ' + medium ]
        self.private_head_comment = '\n'.join(private_head_comment)

        if MANUAL_PLACE_KEY in raw_data and (place_id := raw_data[MANUAL_PLACE_KEY]):
            place = Place.fetch_or_get(place_id.replace('[', '').replace(']', ''))
            ItemPlace.objects.create(
                    place=place,
                    item=single_item
                )

        if DEDUCED_PLACE_NAME_KEY in raw_data and raw_data[DEDUCED_PLACE_NAME_KEY]:
            self.private_history_comment = f"Ort ermittelt: {raw_data[DEDUCED_PLACE_NAME_KEY]}, {raw_data[DEDUCED_PLACE_ID_KEY]}"
        if DATE_COMMENT_KEY in raw_data and (comment := raw_data[DATE_COMMENT_KEY]):
            self.private_history_comment = f"Datierung Kommentar: {comment}"

        print_comments = []
        if FIRST_EDITION_DATE_KEY in raw_data and (first_edition_date := raw_data[FIRST_EDITION_DATE_KEY]):
            print_comments += [ 'Datierung Erstauflage: ' + first_edition_date ]
        if COMMENT_FIRST_EDITION_DATE_KEY in raw_data and (first_edition_date_comment := raw_data[COMMENT_FIRST_EDITION_DATE_KEY]):
            print_comments += [ 'Kommentar Datierung Erstauflage: ' + first_edition_date_comment ]

        if self.RISM_ID_KEY in raw_data and\
            (rism_id := raw_data[self.RISM_ID_KEY].replace('Eintrag', '').replace('besteht', '').replace('schon', '').replace('[', '').replace(']', '').strip()) and\
            rism_id.isnumeric():
            self.rism_id = rism_id

        siglum = raw_data[INSTITUTION_KEY].strip()
        library = Library.objects.filter(siglum = siglum).first() or \
            Library.objects.create(siglum = siglum)
        signature = ItemSignature.objects.create(
                library = library,
                status = BaseSignature.Status.CURRENT,
                signature = raw_data[Manifestation.CURRENT_SIGNATURE_KEY]
            )
        single_item.signatures.add(signature)

        if raw_data[FORMER_SIGNATURE_KEY]:
            former_signature = ItemSignature.objects.create(
                    library = library,
                    status = BaseSignature.Status.FORMER,
                    signature = raw_data[FORMER_SIGNATURE_KEY]
                )
            single_item.signatures.add(former_signature)

        private_title_comments = []
        if GIFT_KEY in raw_data and (gift := raw_data[GIFT_KEY]):
            private_title_comments += [ 'Geschenkvermerk: ' + gift ]

        provenance_comment = []
        if PROVENANCE_KEY + PROVSTATION_SUFFIX + '1' in raw_data:
            provenance_comment = [
                    provenance_string for
                    station in
                    range(3)
                    if (
                        provenance_string := \
                        raw_data[PROVENANCE_KEY + PROVSTATION_SUFFIX + str(station + 1)]
                    )
                ]
            if PROVENANCE_KEY + PROVSTATION_SUFFIX + '4' in raw_data:
                provenance_comment += [ f'\n {raw_data[PROVENANCE_KEY + PROVSTATION_SUFFIX + "4"]}' ]

        if PROVENANCE_KEY in raw_data and (provenance := raw_data[PROVENANCE_KEY]):
            provenance_comment += [ provenance ]

        if OWNER_NOTE_KEY in raw_data and (owner := raw_data[OWNER_NOTE_KEY]):
            provenance_comment += [ f'Besitzvermerk: {owner}' ]

        if source_type_toggle == 'mD':
            single_item.extent = raw_data[EXTENT_KEY]
        elif source_type_toggle == 'aD':
            print_comments += [ 'Umfang: ' + raw_data[EXTENT_KEY] ]
        else:
            single_item.extent = raw_data[EXTENT_KEY]
        self.private_print_comment = '\n'.join(print_comments)

        if PRINT_EXTENT_KEY in raw_data and (print_extent := raw_data[PRINT_EXTENT_KEY]):
            self.extent = print_extent

        single_item.measure = raw_data[MEASURE_KEY]
        single_item.private_provenance_comment = '\n'.join([comment for comment in provenance_comment if comment]).strip()
        private_manuscript_comment = []
        if WATERMARK_KEY in raw_data and (watermark := raw_data[WATERMARK_KEY]):
            private_manuscript_comment += [ 'Wasserzeichen: ' + watermark ]
        if PHYSICAL_FEATURES_KEY in raw_data and (phys_features := raw_data[PHYSICAL_FEATURES_KEY]):
            private_manuscript_comment += [ f'Beschreibung physischer Merkmale: {phys_features}' ]
        single_item.private_manuscript_comment = '\n'.join(private_manuscript_comment)

        if raw_data[TITLE_KEY]:
            RelatedExpression.objects.create(
                    working_title = raw_data[TITLE_KEY],
                    manifestation = self
                )

        if EDITION_TYPE_KEY in raw_data:
            for edition_type in [
                    'choir score',
                    'piano reduction',
                    'particell',
                    'score',
                    'part'
            ]:
                if str(_(edition_type)) in raw_data[EDITION_TYPE_KEY]:
                    setattr(self, edition_type.replace(' ', '_'), True)

        private_title_comments += [ raw_data[DEDICATION_KEY] ]

        if self.is_singleton:
            self.date_diplomatic = raw_data[DIPLOMATIC_DATE_KEY]#.replace(' | ', '\n')
        else:
            single_item.date_diplomatic = raw_data[DIPLOMATIC_DATE_KEY]
        if raw_data[MACHINE_READABLE_DATE_KEY]:
            self.period = Period.parse(raw_data[MACHINE_READABLE_DATE_KEY])
            if 'x' in raw_data[MACHINE_READABLE_DATE_KEY]:
                self.period.assumed = True
            try:
                self.period.parse_display()
            except:
                pass
            self.period.save()
        elif raw_data[DEDUCED_DATE_KEY]:
            self.period = Period.parse(raw_data[DEDUCED_DATE_KEY])
            self.period.inferred = True
            if 'x' in raw_data[DEDUCED_DATE_KEY]:
                self.period.assumed = True
            self.period.save()

        single_item.save()

        relations_comment = []
        if RELATED_PRINT_PUBLISHER_KEY in raw_data:
            if (print_publisher := raw_data[RELATED_PRINT_PUBLISHER_KEY]):
                relations_comment.append(print_publisher)
        if RELATED_PRINT_PLATE_NUMBER_KEY in raw_data:
            if (plate_number := raw_data[RELATED_PRINT_PLATE_NUMBER_KEY]):
                relations_comment.append(plate_number)
        if relations_comment:
            self.private_relations_comment = f'Bezug zu Druck: {", ".join(relations_comment)}'

        if PUBLISHER_KEY in raw_data:
            if publisher := raw_data[PUBLISHER_KEY]:
                if not ('|') in publisher:
                    if publisher == 'RD':
                        publisher = Corporation.objects.create(interim_designator = raw_data[PUBLISHER_NAME])
                        publication = Publication.objects.create(
                                manifestation = self,
                                publisher = publisher
                            )
                    else:
                        publication = Publication.objects.create(
                                manifestation = self,
                                publisher = Corporation.fetch_or_get(raw_data[PUBLISHER_KEY]),
                            )
                    self.plate_number = raw_data[PLATE_NUMBER_KEY]
                    if LOCATION_KEY in raw_data and raw_data[LOCATION_KEY]:
                        for gnd_id in raw_data[LOCATION_KEY].split('|'):
                            place = Place.fetch_or_get(gnd_id.strip())
                            PublicationPlace.objects.create(
                                    place = place,
                                    publication = publication
                                )
                    if DEDUCED_PLACE_ID_KEY in raw_data and raw_data[DEDUCED_PLACE_ID_KEY]:
                        for gnd_id in raw_data[DEDUCED_PLACE_ID_KEY].split('|'):
                            place = Place.fetch_or_get(gnd_id.strip())
                            PublicationPlace.objects.create(
                                    publication = publication,
                                    place = place
                                )

        if LOCATION_KEY in raw_data and raw_data[LOCATION_KEY] and not PUBLISHER_KEY in raw_data:
            for gnd_id in raw_data[LOCATION_KEY].split('|'):
                place = Place.fetch_or_get(gnd_id.strip())
                if self.is_singleton:
                    ManifestationPlace.objects.create(
                            place = place,
                            manifestation = self
                        )
                else:
                    PublicationPlace.objects.create(
                            place = place,
                            publication = publication
                        )
                #self.places.add(place)
        elif DEDUCED_PLACE_ID_KEY in raw_data and raw_data[DEDUCED_PLACE_ID_KEY] and not PUBLISHER_KEY in raw_data:
            for gnd_id in raw_data[DEDUCED_PLACE_ID_KEY].split('|'):
                place = Place.fetch_or_get(gnd_id.strip())
                ManifestationPlace.objects.create(
                        manifestation = self,
                        place = place
                    )
                #self.places.add(place)
            self.place_inferred = True

        if STITCHER_KEY in raw_data and (stitcher := raw_data[STITCHER_KEY]):
            if stitcher == 'RD':
                self.stitcher = Corporation.objects.create(
                        interim_designator = raw_data[STITCHER_NAME]
                    )
            else:
                self.stitcher = Corporation.fetch_or_get(stitcher)
        if PRICE_KEY in raw_data and (price := raw_data[PRICE_KEY]):
            self.price = price

        if FIGURE_KEY in raw_data and raw_data[FIGURE_KEY]:
            self.specific_figure = True

        if PRINT_TYPE_KEY in raw_data and (print_type := raw_data[PRINT_TYPE_KEY]):
            self.print_type = Manifestation.PrintType.parse_from_german(print_type)

        if AUTOGRAPH_HANDWRITING_KEY in raw_data and \
            raw_data[AUTOGRAPH_HANDWRITING_KEY]:
            if source_type_toggle == 'aD':
                annotation = Annotation.objects.create(
                        item = single_item
                    )
                AnnotationHandwriting.objects.create(
                        writer = Person.objects.get(gnd_id = list(fixed_persons.values())[0]),
                        annotation = annotation,
                        medium = raw_data[AUTOGRAPH_HANDWRITING_KEY]
                    )
            else:
                ItemHandwriting.objects.create(
                        writer = Person.objects.get(gnd_id = list(fixed_persons.values())[0]),
                        item = single_item,
                        medium = raw_data[AUTOGRAPH_HANDWRITING_KEY]
                    )

        if FOREIGN_HANDWRITING_KEY in raw_data\
            and raw_data[FOREIGN_HANDWRITING_KEY]:
            for entry in raw_data[FOREIGN_HANDWRITING_KEY].split('),'):
                dubious_writer = False
                if '?' in entry:
                    dubious_writer = True
                writer_gnd_id = Manifestation.extract_gnd_id(entry)
                medium = Manifestation.extract_medium(entry)
                if writer_gnd_id:
                    writer = Person.fetch_or_get(writer_gnd_id)
                    if source_type_toggle == 'aD':
                        annotation = Annotation.objects.create(
                                item = single_item
                            )
                        AnnotationHandwriting.objects.create(
                                writer = writer,
                                annotation = annotation,
                                medium = raw_data[FOREIGN_HANDWRITING_KEY],
                                dubious_writer = dubious_writer
                            )
                    ItemHandwriting.objects.create(
                            writer = writer,
                            item = single_item,
                            medium = medium,
                            dubious_writer = dubious_writer
                        )
                else:
                    fixed_person_found = False
                    for person in fixed_persons:
                        if (gnd_id := fixed_persons[person]):
                            if person in entry:
                                if source_type_toggle == 'aD':
                                    annotation = Annotation.objects.create(
                                            item = single_item
                                        )
                                    AnnotationHandwriting.objects.create(
                                            writer = Person.objects.get(gnd_id = gnd_id),
                                            annotation = annotation,
                                            medium = raw_data[FOREIGN_HANDWRITING_KEY],
                                            dubious_writer = dubious_writer
                                        )
                                ItemHandwriting.objects.create(
                                        writer = Person.objects.get(gnd_id = gnd_id),
                                        item = single_item,
                                        medium = medium,
                                        dubious_writer = dubious_writer
                                    )
                                fixed_person_found = True
                                break
                        else:
                            if person in entry:
                                if source_type_toggle == 'aD':
                                    annotation = Annotation.objects.create(
                                            item = single_item
                                        )
                                    AnnotationHandwriting.objects.create(
                                            writer = Person.objects.get(interim_designator = person),
                                            annotation = annotation,
                                            medium = raw_data[FOREIGN_HANDWRITING_KEY],
                                            dubious_writer = dubious_writer
                                        )
                                ItemHandwriting.objects.create(
                                        writer = Person.objects.get(interim_designator = person),
                                        item = single_item,
                                        medium = medium,
                                        dubious_writer = dubious_writer
                                    )
                                fixed_person_found = True
                                break
                    if not fixed_person_found:
                        if source_type_toggle == 'aD':
                            annotation = Annotation.objects.create(
                                    item = single_item
                                )
                            AnnotationHandwriting.objects.create(
                                    writer = Person.objects.get(interim_designator = person),
                                    annotation = annotation,
                                    medium = raw_data[FOREIGN_HANDWRITING_KEY],
                                    dubious_writer = dubious_writer
                                )
                        ItemHandwriting.objects.create(
                                item = single_item,
                                medium = medium,
                                dubious_writer = dubious_writer
                            )

        if ENVELOPE_TITLE_KEY in raw_data and\
            raw_data[ENVELOPE_TITLE_KEY]:
            writer_medium_list = []
            if ENVELOPE_TITLE_WRITER_KEY in raw_data and\
                raw_data[ENVELOPE_TITLE_WRITER_KEY]:
                for entry in split('\$|\),', raw_data[ENVELOPE_TITLE_WRITER_KEY]):
                    writer_gnd_id = Manifestation.extract_gnd_id(entry)
                    if writer_gnd_id:
                        writer_medium_list += [{
                                'writer': Person.fetch_or_get(writer_gnd_id),
                                'medium': Manifestation.extract_medium(entry),
                                'dubious_writer': True if '?' in entry else False
                            }]
                    else:
                        fixed_person_found = False
                        for person in fixed_persons:
                            if (gnd_id := fixed_persons[person]):
                                if person in entry:
                                    writer_medium_list += [{
                                            'writer': Person.objects.get(gnd_id = gnd_id),
                                            'medium': Manifestation.extract_medium(entry),
                                            'dubious_writer': True if '?' in entry else False
                                        }]
                                    fixed_person_found = True
                                    break
                            else:
                                if person in entry:
                                    writer_medium_list += [{
                                            'writer': Person.objects.get(interim_designator = person),
                                            'medium': Manifestation.extract_medium(entry),
                                            'dubious_writer': True if '?' in entry else False
                                        }]
                                    fixed_person_found = True
                                    break
                        if not fixed_person_found:
                            print(f"no writer found for envelope title")

            if ENVELOPE_TITLE_MEDIUM_KEY in raw_data:
                writer_medium_list += [{
                        'writer': Person.objects.get(gnd_id = list(fixed_persons.values())[0]),
                        'medium': raw_data[ENVELOPE_TITLE_MEDIUM_KEY],
                        'dubious_writer': False
                    }]

            manifestation_title_list = []
            for i, title in enumerate(raw_data[ENVELOPE_TITLE_KEY].split('$')):
                manifestation_title_list += [ ManifestationTitle.objects.create(
                        title = title,
                        title_type = TitleTypes.ENVELOPE_OR_TITLE_PAGE,
                        manifestation = self
                    ) ]
                #manifestation_title_list += [ ManifestationTitle.parse_from_csv(
                        #title = title.strip(),
                        #title_type = TitleTypes.ENVELOPE_OR_TITLE_PAGE,
                        #manifestation = self
                    #).save() ]

            if len(manifestation_title_list) == 1 and len(writer_medium_list) == 1:
                ManifestationTitleHandwriting.objects.create(
                        writer = writer_medium_list[0]['writer'],
                        medium = writer_medium_list[0]['medium'],
                        dubious_writer = writer_medium_list[0]['dubious_writer'],
                        manifestation_title = manifestation_title_list[0]
                    )

            if len(manifestation_title_list) == 1 and len(writer_medium_list) > 1:
                for writer_medium in writer_medium_list:
                    ManifestationTitleHandwriting.objects.create(
                            writer = writer_medium['writer'],
                            medium = writer_medium['medium'],
                            dubious_writer = writer_medium['dubious_writer'],
                            manifestation_title = manifestation_title_list[0],
                        )

            if len(manifestation_title_list) > 1 and len(writer_medium_list) == 1:
                for manifestation_title in manifestation_title_list:
                    ManifestationTitleHandwriting.objects.create(
                            writer = writer_medium_list[0]['writer'],
                            medium = writer_medium_list[0]['medium'],
                            dubious_writer = writer_medium_list[0]['dubious_writer'],
                            manifestation_title = manifestation_title,
                        )

            if len(manifestation_title_list) > 1 and len(writer_medium_list) > 1:
                if len(manifestation_title_list) != len(writer_medium_list):
                    print('length of manifestation title list and writer medium list differ')
                else:
                    for i, writer_medium in enumerate(writer_medium_list):
                        ManifestationTitleHandwriting.objects.create(
                                writer = writer_medium['writer'],
                                medium = writer_medium['medium'],
                                dubious_writer = writer_medium['dubious_writer'],
                                manifestation_title = manifestation_title_list[i],
                            )

        if HEAD_TITLE_KEY in raw_data and\
            raw_data[HEAD_TITLE_KEY]:
            writer_medium_list = []
            if HEAD_TITLE_WRITER_KEY in raw_data and\
                raw_data[HEAD_TITLE_WRITER_KEY]:
                for entry in split('\$|\),', raw_data[HEAD_TITLE_WRITER_KEY]):
                    writer_gnd_id = Manifestation.extract_gnd_id(entry)
                    if writer_gnd_id:
                        writer_medium_list += [{
                                'writer': Person.fetch_or_get(writer_gnd_id),
                                'medium': Manifestation.extract_medium(entry),
                                'dubious_writer': True if '?' in entry else False
                            }]
                    else:
                        fixed_person_found = False
                        for person in fixed_persons:
                            if (gnd_id := fixed_persons[person]):
                                if person in entry:
                                    writer_medium_list += [{
                                            'writer': Person.objects.get(gnd_id = gnd_id),
                                            'medium': Manifestation.extract_medium(entry),
                                            'dubious_writer': True if '?' in entry else False
                                        }]
                                    fixed_person_found = True
                                    break
                            else:
                                if person in entry:
                                    writer_medium_list += [{
                                            'writer': Person.objects.get(interim_designator = person),
                                            'medium': Manifestation.extract_medium(entry),
                                            'dubious_writer': True if '?' in entry else False
                                        }]
                                    fixed_person_found = True
                                    break
                        if not fixed_person_found:
                            print(f"no writer found for head title")

            if HEAD_TITLE_MEDIUM_KEY in raw_data:
                writer_medium_list += [{
                        'writer': Person.objects.get(gnd_id = list(fixed_persons.values())[0]),
                        'medium': raw_data[HEAD_TITLE_MEDIUM_KEY],
                        'dubious_writer': False
                    }]

            manifestation_title_list = []
            for i, title in enumerate(raw_data[HEAD_TITLE_KEY].split('$')):
                manifestation_title_list += [ ManifestationTitle.objects.create(
                        title = title,
                        title_type = TitleTypes.HEAD_TITLE,
                        manifestation = self
                    ) ]
                #manifestation_title_list += [ ManifestationTitle.parse_from_csv(
                        #title = title.strip(),
                        #title_type = TitleTypes.HEAD_TITLE,
                        #manifestation = self
                    #).save() ]

            if len(manifestation_title_list) == 1 and len(writer_medium_list) == 1:
                ManifestationTitleHandwriting.objects.create(
                        writer = writer_medium_list[0]['writer'],
                        medium = writer_medium_list[0]['medium'],
                        dubious_writer = writer_medium_list[0]['dubious_writer'],
                        manifestation_title = manifestation_title_list[0]
                    )

            if len(manifestation_title_list) == 1 and len(writer_medium_list) > 1:
                for writer_medium in writer_medium_list:
                    ManifestationTitleHandwriting.objects.create(
                            writer = writer_medium['writer'],
                            medium = writer_medium['medium'],
                            dubious_writer = writer_medium['dubious_writer'],
                            manifestation_title = manifestation_title_list[0]
                        )

            if len(manifestation_title_list) > 1 and len(writer_medium_list) == 1:
                for manifestation_title in manifestation_title_list:
                    ManifestationTitleHandwriting.objects.create(
                            writer = writer_medium_list[0]['writer'],
                            medium = writer_medium_list[0]['medium'],
                            dubious_writer = writer_medium_list[0]['dubious_writer'],
                            manifestation_title = manifestation_title
                        )

            if len(manifestation_title_list) > 1 and len(writer_medium_list) > 1:
                if len(manifestation_title_list) != len(writer_medium_list):
                    print('length of manifestation title list and writer medium list differ')
                else:
                    for i, writer_medium in enumerate(writer_medium_list):
                        ManifestationTitleHandwriting.objects.create(
                                writer = writer_medium['writer'],
                                medium = writer_medium['medium'],
                                dubious_writer = writer_medium['dubious_writer'],
                                manifestation_title = manifestation_title_list[i]
                            )

        if source_type_toggle == 'mD':
            if TITLE_MANUAL_ADDITIONS_KEY in raw_data and (title_addition := raw_data[TITLE_MANUAL_ADDITIONS_KEY]):
                private_title_comments += [ title_addition ]
            if HEAD_TITLE_MANUAL_ADDITIONS_KEY in raw_data and (title_addition := raw_data[HEAD_TITLE_MANUAL_ADDITIONS_KEY]):
                private_title_comments += [ title_addition ]
        if source_type_toggle == 'aD':
            if HEAD_TITLE_MANUAL_ADDITIONS_KEY in raw_data and (title_addition := raw_data[HEAD_TITLE_MANUAL_ADDITIONS_KEY]):
                Annotation.objects.create(
                        item = single_item,
                        is_title = True,
                        description_title_correction = title_addition
                    )
            if TITLE_MANUAL_ADDITIONS_KEY in raw_data and (title_addition := raw_data[TITLE_MANUAL_ADDITIONS_KEY]):
                Annotation.objects.create(
                        item = single_item,
                        is_title = True,
                        description_title_correction = title_addition
                    )
        #only makes sense if doubles may be detected and overriding may be activated
        if ENVELOPE_TITLE_COMMENT_KEY in raw_data and (comment := raw_data[ENVELOPE_TITLE_COMMENT_KEY]):
            private_title_comments += ['Kommentar Umschlagstitel: ' + comment]
        if HEAD_TITLE_COMMENT_KEY in raw_data and (comment := raw_data[HEAD_TITLE_COMMENT_KEY]):
            private_title_comments += ['Kommentar Kopftitel: ' + comment]

        if DEDICATION_COMMENT_KEY in raw_data and (comment := raw_data[DEDICATION_COMMENT_KEY]):
            private_title_comments += [ 'Kommentar Widmung: ' + comment ]

        self.private_dedication_comment = '\n'.join(private_title_comments)

        if raw_data[TITLE_DIGITAL_COPY_KEY]:
            ItemDigitalCopy.objects.create(
                    item = single_item,
                    url = raw_data[TITLE_DIGITAL_COPY_KEY],
                    link_type = None
                )

        if raw_data[DIGITAL_COPY_KEY]:
            ItemDigitalCopy.objects.create(
                    item = single_item,
                    url = raw_data[DIGITAL_COPY_KEY]
                )

    def render_title_prefix(self):
        if self.source_type == Manifestation.SourceType.MODIFIED_PRINT:
            if related_manifestation := self.get_related_manifestation():
                related_manifestation.__class__ = self.__class__
                return related_manifestation.render_title_prefix()

        collection_prefix = super().render_title_prefix()
        if self.is_singleton:
            return collection_prefix

        publisher_addition = self.period
        if self.plate_number:
            publisher_addition = self.plate_number

        publisher_string = _('<< publisher >>')
        if self.publications.first() and self.publications.first().publisher:
            publisher_string = self.publications.first().publisher.get_designator()

        return f"{collection_prefix} {publisher_string} {publisher_addition}"

    #def render_title(self, prefix):
        #if self.is_singleton:
            #return super().render_title(prefix)

        #if self.missing_item:
            #return f"{catalog_number} unbekannt {numerus_currens}"

        #publisher_addition = self.period
        #if self.plate_number:
            #publisher_addition = self.plate_number

        #publisher_string = _('<< publisher >>')
        #if self.publications.first() and self.publications.first().publisher:
            #publisher_string = self.publications.first().publisher.get_designator()

        #prefix = f"{publisher_string} {publisher_addition}"

        #return super().render_title(prefix)

    def __str__(self):
        if self.get_current_signature_normalized():
            candidates = SearchQuerySet().models(Manifestation).filter(SQ(signature_normalized=self.get_current_signature_normalized()))
            for other in candidates:
                if other.pk != str(self.pk) and other.object.standardized_search_entry() == self.standardized_search_entry():
                    return f'{self.pk} {self.standardized_search_entry()}'

        return self.standardized_search_entry()


class ManifestationTitle(DmRismManifestationTitle):
    class Meta:
        proxy = True

    def parse_from_csv(title, title_type, manifestation, writer = None, medium = None):
        manifestation_title = ManifestationTitle.objects.create(
                title_type = title_type,
                manifestation = manifestation,
                writer = writer,
                medium = medium
            )
        manifestation_title.title = title#.replace('|', '\n')

        return manifestation_title

class Item (EdwocaUpdateUrlMixin, DmRismItem):
    class Meta:
        proxy = True

    @property
    def manifestation(self):
        return Manifestation.objects.get(pk = self.manifestation_id)

    @manifestation.setter
    def manifestation(self, value):
        self.manifestation_id = value.pk

    def get_manifestation_url(self):
        return reverse(f'edwoca:manifestation_update', kwargs={'pk': self.manifestation.id})

    #def __str__(self):
        #manifestation = self.manifestation
        ##if (title := self.manifestation.working_title):
            #return f'{super().__str__()} {title}'
        #return super().__str__()


class WeBaseClass(EdwocaUpdateUrlMixin, WemiBaseClass):
    class Meta:
        abstract = True

    def get_alt_titles(self):
        return ', '.join(alt_title.title for alt_title in self.titles.filter(status=Status.ALTERNATIVE))

    def get_pref_title(self):
        # Fetch all titles related to this instance in one query
        titles = self.titles.all()

        primary_title = next((t.title for t in titles if t.status == Status.PRIMARY), None)
        if primary_title:
            return primary_title

        temporary_title = next((t.title for t in titles if t.status == Status.TEMPORARY), None)
        if temporary_title:
            return f"{temporary_title} (T)"

        alternative_title = next((t.title for t in titles if t.status == Status.ALTERNATIVE), None)
        if alternative_title:
            return f"{alternative_title} (A)"

        return '<ohne Titel>'


class EventContributor(models.Model):
    class Role(models.TextChoices):
        COMPOSER = 'CP', _('Composer')
        WRITER = 'WR', _('Writer')
        TRANSLATOR = 'TR', _('Translator')
        POET = 'PT', _('Poet')
        DEDICATEE = 'DD', _('Dedicatee')

    event = models.ForeignKey(
        'Event',
        on_delete=models.CASCADE
    )
    person = models.ForeignKey(
        'dmad.Person',
        on_delete=models.CASCADE
    )
    role = models.CharField(max_length=10, choices=Role, default=Role.COMPOSER)


class WemiTitle(models.Model):
    class Meta:
        ordering = ['title']
        abstract = True

    title = models.CharField(
        max_length=100,
        verbose_name=_('title')
    )
    status = models.CharField(
        max_length=1,
        choices=Status,
        default=Status.PRIMARY,
        verbose_name=_('status')
    )
    language = models.CharField(
        max_length=15,
        choices=Language,
        default=Language['DE'],
        verbose_name=_('language')
    )

    def __str__(self):
        return self.title

    def to_mei(self):
        title = ET.Element('title')
        if self.status == Status.ALTERNATIVE:
            title.attrib['type'] = 'alternative'
        title.text = self.title
        title.attrib['lang'] = to_iso639_1(self.language)
        return title


class Event(models.Model):
    class Type(models.TextChoices):
        PUBLISHED = 'PUB', _('Published')

    period = models.OneToOneField(
            'dmad.Period',
            on_delete=models.SET_NULL,
            null = True,
            blank = True,
            related_name = 'event'
        )
    event_type = models.CharField(
            max_length=10,
            choices=Type,
            default=Type.PUBLISHED
        )
    contributors = models.ManyToManyField(
            'dmad.Person',
            through = 'EventContributor'
        )
    place = models.ForeignKey(
            'dmad.Place',
            on_delete=models.SET_NULL,
            null = True
        )


class ItemModification(models.Model):
    collection_component = models.ForeignKey(
            'dmrism.RelatedExpression',
            on_delete = models.SET_NULL,
            null = True,
            blank = True,
            related_name = 'modifications'
        )
    modification_description = models.TextField(
            null = True,
            blank = True,
            verbose_name = _('description of modification')
        )
    item = models.ForeignKey(
            'dmrism.Item',
            related_name = 'modifications',
            on_delete = models.CASCADE
        )
    related_expression = models.ForeignKey(
            'Expression',
            related_name = 'relating_modifications',
            on_delete = models.SET_NULL,
            null = True
        )
    related_work = models.ForeignKey(
            'Work',
            related_name = 'relating_modifications',
            on_delete = models.SET_NULL,
            null = True
        )
    period = models.OneToOneField(
            'dmad.Period',
            related_name = 'modification',
            on_delete = models.SET_NULL,
            null = True
        )
    note = models.TextField(
            null = True,
            blank = True,
            verbose_name = _('note')
        )
    is_addition = models.BooleanField(
            default = False,
            verbose_name = _('addition')
        )
    is_correction = models.BooleanField(
            default = False,
            verbose_name = _('correction')
        )
    is_note = models.BooleanField(
            default = False,
            verbose_name = _('note')
        )
    is_title = models.BooleanField(
            default = False,
            verbose_name = _('title')
        )

    def render_writer(self):
        if handwriting := self.handwritings.first():
            if writer := handwriting.writer:
                writer_string = str(writer)
                if handwriting.dubious_writer:
                    if handwriting.medium:
                        return f'[{writer_string}] ({handwriting.medium})'
                    else:
                        return f'[{writer_string}]'
                if handwriting.medium:
                    return f'({writer_string}, {handwriting.medium})'
                else:
                    return f'({writer_string})'
            return _('<writer>')
        return _('<handwriting>')

    def __str__(self):
        if self.period:
            return f'{self.period} {str(self.render_writer())}'
        else:
            return str(self.render_writer())

    def ensure_period(self):
        if self.period is None:
            self.period = Period.objects.create()
            self.save(update_fields=['period'])
        return self.period


class ModificationHandwriting(BaseHandwriting):
    modification = models.ForeignKey(
            'ItemModification',
            related_name = 'handwritings',
            on_delete = models.CASCADE
        )


class Genre(models.Model):
    genre_name = models.CharField(
        max_length = 200,
        null = True,
        blank = True
    )
    definition = models.TextField(
        null = True,
        blank = True
    )
    dmad_genre = models.ForeignKey(
        'dmad.SubjectTerm',
        null = True,
        on_delete = models.SET_NULL
    )

    def __str__(self):
        return self.genre_name
