import re
from .base import *
from ..rism_tools import get_rism_data
from .item import ItemDigitalCopy, BaseDigitalCopy, BaseSignature
from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from .item import Item, ItemSignature, Library
from dmad_on_django.models import Language, Period
from dmad_on_django.models.base import DocumentationStatusMixin
from iso639 import find as lang_find
from liszt_util.tools import RenderRawJSONMixin, pad_numbers
from liszt_util.models import Sortable


class TitleTypes(models.TextChoices):
    ELSE = 'EL', _('other title position')
    HEAD_TITLE = 'HT', _('Head Title')
    TITLE_PAGE = 'TP', _('Title Page')
    ENVELOPE = 'EN', _('Envelope')
    ENVELOPE_OR_TITLE_PAGE = 'ET', _('Envelope or Title Page')


class RelatedExpression(models.Model):
    working_title = models.TextField(
            null = True,
            verbose_name = _('working title'),
            blank = True
        )
    manifestation = models.ForeignKey(
            'Manifestation',
            on_delete = models.CASCADE,
            related_name = 'expression_relations',
            null = True
        )

    def __str__(self):
        return self.working_title or ''


class Manifestation(Sortable, RenderRawJSONMixin, WemiBaseClass, TrackedModel):
    class Meta:
        ordering = ['-needs_review', 'order_index']

    class PartLabel(models.TextChoices):
        JOINED = 'j', _('joined')
        SEPARATED = 's', _('separated')

    class ManifestationForm(models.TextChoices):
        PROOF = 'PR', _('proof'),
        SKETCH = 'SK', _('sketch')

    class PrintType(models.TextChoices):
        PLATE_PRINT = 'P', _('Plate Print')
        LITHOGRAPH = 'L', _('Lithograph')

        def parse_from_german(german_string):
            match german_string.lower():
                case 'plattendruck' | 'platte':
                    return Manifestation.PrintType.PLATE_PRINT
                case 'lithographie':
                    return Manifestation.PrintType.LITHOGRAPH

    class SourceType(models.TextChoices):
        TRANSCRIPT = 'TSC', _('transcript')
        CORRECTED_TRANSCRIPT = 'CTS', _('transcript with autograph entries')
        AUTOGRAPH = 'AUT', _('autograph')
        QUESTIONABLE_AUTOGRAPH = 'QAU', _('questionable autograph')
        MODIFIED_PRINT = 'MPR', _('modified print')
        PRINT = 'PRT', _('print')

        def parse_from_rism(rism_string):
            match rism_string:
                case 'Autograph manuscript':
                    return Manifestation.SourceType.AUTOGRAPH
                case 'Manuscript copy':
                    return Manifestation.SourceType.TRANSCRIPT

        def parse(string):
            match string.lower():
                case 'autograph':
                    return Manifestation.SourceType.AUTOGRAPH
                case 'copy':
                    return Manifestation.SourceType.TRANSCRIPT
                case 'correctedcopy':
                    return Manifestation.SourceType.CORRECTED_TRANSCRIPT
                case 'print':
                    return Manifestation.SourceType.PRINT
                case 'correctedprint':
                    return Manifestation.SourceType.CORRECTED_TRANSCRIPT

    class State(models.TextChoices):
        COMPLETE= 'CP', _('complete')
        INCOMPLETE= 'INC', _('incomplete')

    # denormalized textfield holding signature for manuscripts and publisher/plate number for prints
    sorting_key = models.TextField(
            default = ''
        )
    source_title = models.TextField(
            blank = True,
            verbose_name = _('source title'),
            default = ''
        )
    title_page = models.TextField(
            blank = True,
            verbose_name = _('title page diplomatic'),
            default = ''
        )
    rism_id_unaligned = models.BooleanField(default=False)
    temporary = models.BooleanField(default=False)
    temporary_target = models.ForeignKey(
            'Manifestation',
            on_delete = models.SET_NULL,
            related_name = 'temporary_copy',
            null = True
        )
    # move to edwoca?
    period = models.OneToOneField(
            'dmad.Period',
            on_delete = models.SET_NULL,
            null = True,
            blank = True,
        )
    places = models.ManyToManyField(
            'dmad.Place',
            through = 'ManifestationPlace'
        )
    related_manifestations = models.ManyToManyField(
            'Manifestation',
            through = 'RelatedManifestation'
        )
    manifestation_form = models.CharField(
            max_length=10,
            choices = ManifestationForm.choices,
            default = None,
            blank = True,
            null = True,
            verbose_name = _('manifestation form')
        )
    source_type = models.CharField(
            max_length = 5,
            choices = SourceType.choices,
            default = SourceType.AUTOGRAPH,
            blank = True,
            null = True,
            verbose_name = _('source type')
        )
    print_type = models.CharField(
            max_length = 10,
            choices = PrintType,
            default = None,
            null = True,
            blank = True,
            verbose_name = _('print type')
        )
    state = models.CharField(
            max_length = 10,
            choices = State,
            default = State.COMPLETE,
            verbose_name = _('state')
        )
    extent = models.TextField(
            blank = True,
            verbose_name = _('extent'),
            default = ''
        )
    bib = models.ManyToManyField(
            'bib.ZotItem',
            through = 'ManifestationBib'
        )
    language = models.CharField(
            max_length = 15,
            choices = Language,
            default = None,
            null = True,
            verbose_name = _('language')
        )
    watermark = models.TextField(
            max_length = 100,
            blank = True,
            verbose_name = _('watermark'),
            default = ''
        )
    watermark_url = models.URLField(
            blank=True,
            verbose_name = _('watermark url'),
            null = True
        )
    is_singleton = models.BooleanField(default=False)
    is_collection = models.BooleanField(default=False)
    missing_item = models.BooleanField(default=False)
    # move to edwoca?
    numerus_currens = models.IntegerField(
            null = True,
            unique = True
        )
    rism_id = models.CharField(
            max_length=20,
            blank = True,
            verbose_name = _('RISM id'),
            default = ''
        )
    raw_data = models.TextField(
            blank = True,
            default = ''
        )
    date_diplomatic = models.TextField(
            blank = True,
            verbose_name = _('diplomatic date'),
            default = ''
        )
    print_extent = models.TextField(
            blank = True,
            verbose_name = _('print extent'),
            default = ''
        )
    private_head_comment = models.TextField(
            blank = True,
            verbose_name = _('private head comment'),
            default = ''
        )
    private_relations_comment = models.TextField(
            blank = True,
            verbose_name = _('private relations comment'),
            default = ''
        )
    private_title_comment = models.TextField(
            blank = True,
            verbose_name = _('private title comment'),
            default = ''
        )
    private_history_comment = models.TextField(
            blank = True,
            verbose_name = _('private history comment'),
            default = ''
        )
    private_dedication_comment = models.TextField(
            blank = True,
            verbose_name = _('private dedication comment'),
            default = ''
        )
    private_print_comment = models.TextField(
            blank = True,
            verbose_name = _('private print comment'),
            default = ''
        )
    taken_information = models.TextField(
            blank = True,
            verbose_name = _('taken information'),
            default = ''
        )
    stitcher = models.ForeignKey(
            'dmad.Corporation',
            related_name = 'stitched_manifestations',
            on_delete = models.SET_NULL,
            null = True,
        )
    specific_figure = models.BooleanField(
            default = False,
            verbose_name = _('specific figure')
        )
    plate_number = models.CharField(
            max_length=20,
            blank = True,
            verbose_name = _('plate number'),
            default = ''
        )
    authorized_edition = models.BooleanField(
            default = False,
            verbose_name = _('authorized edition')
        )
    first_edition = models.BooleanField(
            default = False,
            verbose_name = _('first edition')
        )
    part = models.BooleanField(
            default = False,
            verbose_name = _('part')
        )
    further_edition = models.BooleanField(
            default = False,
            verbose_name = _('further edition')
        )
    choir_score = models.BooleanField(
            default = False,
            verbose_name = _('choir score')
        )
    piano_reduction = models.BooleanField(
            default = False,
            verbose_name = _('piano reduction')
        )
    particell = models.BooleanField(
            default = False,
            verbose_name = _('particell')
        )
    score = models.BooleanField(
            default = False,
            verbose_name = _('score')
        )
    part_of = models.ForeignKey(
            'Manifestation',
            related_name = 'collection_parts',
            on_delete = models.SET_NULL,
            null = True
        )
    part_label = models.CharField(
            max_length = 1,
            choices = PartLabel,
            default = None,
            null = True,
            verbose_name = _('part label')
        )
    component_of = models.ForeignKey(
            'Manifestation',
            related_name = 'collection_components',
            on_delete = models.SET_NULL,
            null = True
        )
    is_text = models.BooleanField(
            default = False,
            verbose_name = _('is text')
        )
    _group_field_names = ['part_of', 'component_of']
    is_lyrics = models.BooleanField(
            default = False,
            verbose_name = _('is lyrics')
        )
    is_program = models.BooleanField(
            default = False,
            verbose_name = _('is program')
        )
    is_explanation = models.BooleanField(
            default = False,
            verbose_name = _('is explanation')
        )
    price = models.CharField(
            max_length = 50,
            verbose_name = _('price'),
            null = True,
            blank = True
        )
    edition_by_source = models.CharField(
            max_length = 200,
            null = True,
            blank = True,
            verbose_name = _('edition by source')
        )
    is_partial_edition = models.BooleanField(
            default = False,
            verbose_name = _('partial edition')
        )
    without_proof_copy = models.BooleanField(
            default = False,
            verbose_name = _('without proof copy')
        )

    def get_related_manifestation(self):
        if self.source_type != Manifestation.SourceType.MODIFIED_PRINT:
            raise Exception('Tried to retrieve the related manifestation of a non modified print manifestation')

        related_manifestation = (
            self.source_manifestation_of
            .filter(label = RelatedManifestation.Label.DERIVATIVE)
            .first()
        )

        if related_manifestation:
            return related_manifestation.target_manifestation
        return None

    @property
    def constituent_of(self):
        if self.part_of:
            return self.part_of
        if self.component_of:
            return self.component_of
        raise Exception('Called constituent of on a non constituent')

    @property
    def collection_constituents(self):
        return self.collection_parts.order_by().union(self.collection_components.order_by()).order_by('order_index')

    @property
    def may_have_component(self):
        return self.is_collection or self.part_of is not None

    def get_absolute_url(self):
        return reverse('dmrism:manifestation_detail', kwargs={'pk': self.id})

    def template_item(self):
        return self.items.get(is_template=True)

    def get_pref_title(self):
        return self.__str__()

    def set_collection(self, is_collection = False):
        if is_collection:
            # set collection
            self.is_collection = True
        else:
            # unset collection
            self.is_collection = False

    def get_edition_type(self):
        potential_edition_types = [
                'choir_score',
                'piano_reduction',
                'particell',
                'score',
                'part'
            ]

        return self._render_types(potential_edition_types)

    def get_source_type(self):
        potential_source_types = [
                #'album_page',
                #'performance_material',
                'authorized_edition',
                'first_edition',
                'part',
                'further_edition',
                #'correction_sheet',
                #'stitch_template',
                #'dedication_item'
            ]

        return self._render_types(potential_source_types)

    def _render_types(self, types):
        truthy_types = [ str(getattr(Manifestation, t).field.verbose_name) for t in types if getattr(self, t) ]

        if truthy_types:
            return ', '.join(truthy_types)
        return False

    def render_title_body(self):
        if self.source_type == Manifestation.SourceType.MODIFIED_PRINT:
            if related_manifestation := self.get_related_manifestation():
                return related_manifestation.source_title
        if self.expression_relations.count() == 1 and (working_title := self.expression_relations.first().working_title):
            return working_title
        return self.source_title or str(_('empty'))


    def render_title(self):
        return ' '.join([
                self.render_title_prefix(),
                self.render_title_body(),
                self.render_title_suffix()
            ])

    def render_title_suffix(self):
        if self.source_type:
            return f'({self.get_source_type_display()})'
        return ''

    def standardized_search_entry(self):
        return self.render_title()

    def render_title_prefix(self):
        signature = self.get_current_signature()
        if self.is_collection:
            collection = _('coll')
            return self.mark_needs_review(f'({collection}) {signature}')
        if self.part_of:
            part = _('pt')
            return self.mark_needs_review(f'({part}) {signature}')
        if self.component_of:
            component = _('cmp')
            return self.mark_needs_review(f'({component}) {signature}')
        return self.mark_needs_review(signature)

    def __str__(self):
        return self.standardized_search_entry()

    def save(self, *args, **kwargs):
        if self.pk and not self.is_singleton:
            if self.publications.count():
                first_publication = self.publications.first()
                if (first_publisher := first_publication.publisher):
                    year = ''
                    if (period := self.period) and (not_before := period.not_before):
                        year = not_before.year
                    # put plate numbers before years
                    plate_or_year = 'a' + pad_numbers(self.plate_number, 15) or 'z' + str(year)
                    self.sorting_key = first_publisher.get_default_name() + plate_or_year

        if not self.period:
            self.period = Period.objects.create()
        # chatgpt sagt das soll nach clean und nicht nach save
        if self.pk:
            old_manifestation = Manifestation.objects.filter(id = self.id).first()
            if old_manifestation:
                old_rism_id = old_manifestation.rism_id
                if old_rism_id != self.rism_id:
                    self.rism_id_unaligned = True
            if self.is_singleton and self.items.count() > 1:
                raise ValidationError("A singleton manifestation cannot have more than one item.")

        super().save(*args, **kwargs)


    def unset_singleton(self):
        self.is_singleton = False

    def set_singleton(self):
        if self.items.count() > 1:
            raise Exception('A print with more than one item was declared a manuscript.')

        self.is_singleton = True
        if self.items.count() == 0 and not self.missing_item:
            self.items.create()

    def set_missing(self):
        if self.items.count() > 1:
            raise Exception('A manifestation with more than one item was declared as missing items.')
        self.items.all().delete()

        self.missing_item = True
        max_numerus_currens_manifestation = Manifestation.objects.filter(missing_item = True).order_by('numerus_currens').last()
        if max_numerus_currens_manifestation:
            self.numerus_currens = max_numerus_currens_manifestation.numerus_currens + 1
        else:
            self.numerus_currens = 1

    def unset_missing(self):
        self.items.create()
        self.missing_item = False

    def pull_rism_data(self, singleton = None):
        HANDWRITING_MARKER = 'Schrift: '
        PAPER_MARKER = 'Papier: '

        data = get_rism_data(self.rism_id)
        self.raw_data = data.as_json()

        location = data.get('852')
        siglum = location.get('a')
        library = Library.objects.filter(siglum = siglum).first() or \
            Library.objects.create(
                    siglum = siglum,
                    name = location.get('e')
                )
        if library.name == '' or not library.name:
            library.name = location.get('e')
            library.save()

        if self.items.count() == 0:
            signature = ItemSignature.objects.create(
                    library = library,
                    status = ItemSignature.Status.CURRENT,
                    signature = location.get('c')
                )
            item = Item.objects.create(
                    manifestation = self
                )
            item.signatures.add(signature)

            if location.get('d'):
                signature = ItemSignature.objects.create(
                        library = library,
                        status = ItemSignature.Status.FORMER,
                        signature = location.get('d')
                    )
                item.signatures.add(signature)

        if data.get('240') and data.get('240').get('k'):
            manifestation_form_key = data.get('240').get('k').upper()
            if hasattr(Manifestation.ManifestationForm, manifestation_form_key):
                self.manifestation_form = getattr(Manifestation.ManifestationForm, manifestation_form_key)

        # beispiel für former owner: 1001340874
        personal_names = data.get_fields('700')
        corporate_names = data.get_fields('710')
        comment = [ self.private_comment or '' ]
        comment += [
                f"Widmungsträger:in (Person): {personal_name.get('a')}"
                for personal_name
                in personal_names
                if personal_name.get('4') == 'dte'
            ]
        comment += [
                f"Widmungsträger:in (Institution): {corporate_name.get('a')}"
                for corporate_name
                in corporate_names
                if corporate_name.get('4') == 'dte'
            ]
        comment += [
                f"Vormalige:r Besitzer:in (Person): {personal_name.get('a')}"
                for personal_name
                in personal_names
                if personal_name.get('4') == 'fmo'
            ]
        comment += [
                f"Vormalige:r Besitzer:in (Institution): {corporate_name.get('a')}"
                for corporate_name
                in corporate_names
                if corporate_name.get('4') == 'fmo'
            ]

        if not self.private_head_comment:
            self.private_head_comment = ''

        private_head_comment = []
        if data.get('031'):
            if tempo := data.get('031').get('d'):
                private_head_comment += [ 'Tempo (RISM): ' + tempo ]
            if metronom := data.get('031').get('q'):
                private_head_comment += [ 'Metronom (RISM): ' + metronom ]
            if textincipit := data.get('031').get('t'):
                private_head_comment += [ 'Text-Incipit (RISM): ' + textincipit ]

        if data.get('774'):
            private_head_comment += [
                    'Untergeordnete Manifestationen (RISM-ID): ' +
                    ', '.join(
                        field.get('w').replace('sources/', '') for
                        field in
                        data.get_fields('774')
                    )
                ]

        self.private_head_comment = '\n'.join([self.private_head_comment] + private_head_comment)

        language_code = data.get('041')
        if language_code:
            self.language = Language[lang_find(language_code.get('a'))['iso639_1'].upper()]

        imprint = data.get_fields('260')
        comment += [
                f"Ort: {field.get('a')}"
                for field
                in imprint
                if field.get('a')
            ]

        # - ascertain order from rism
        for host_item_entry in data.get_fields('773'):
            target_rism_id = host_item_entry.get('w').replace('sources/', '')
            target_manifestation = Manifestation.get_or_create(target_rism_id, singleton)
            target_manifestation.set_collection(True)
            target_manifestation.save()
            self.part_of = target_manifestation
            self.part_label = Manifestation.PartLabel.JOINED
            #RelatedManifestation.objects.create(
                    #source_manifestation = self,
                    #target_manifestation = target_manifestation,
                    #label = RelatedManifestation.Label.IS_PART_OF
                #)

        for electronic_location in data.get_fields('856'):
            ItemDigitalCopy.objects.create(
                    item = self.items.all()[0],
                    url = electronic_location.get('u'),
                    link_type = BaseDigitalCopy.LinkType.parse(electronic_location.get('x'))
                )

        general_notes = data.get_fields('500')
        #self.extent = '\n'.join(
                #note.get('a').replace(EXTENT_MARKER, '')
                #for note
                #in general_notes
                #if note.get('a').startswith(EXTENT_MARKER)
            #)

        self.measure = '\n'.join(
                note.get('a').replace(PAPER_MARKER, '')
                for note
                in general_notes
                if note.get('a').startswith(PAPER_MARKER)
            )

        comment += [
                general_note.get('a')
                for general_note
                in general_notes
                if general_note.get('a').startswith(HANDWRITING_MARKER)
            ]
        self.private_comment = '\n'.join(line for line in comment if line)

        if singleton is not None:
            self.is_singleton = singleton

        self.rism_id_unaligned = False

        return self

    def get_or_create(rism_id, singleton):
        manifestation = Manifestation.objects.filter(rism_id = rism_id).first()
        if not manifestation:
            manifestation = Manifestation.objects.create(rism_id = rism_id)
            manifestation.pull_rism_data(singleton)
            manifestation.save()
        return manifestation

    def get_single_item(self):
        if self.is_singleton:
            if self.items.count():
                return self.items.first()
            raise Exception('You are trying to retrieve the single item of a singleton manifestation which has zero items.')
        raise Exception('You are trying to retrieve a single item from a non singleton manifestation.')

    def get_current_signature(self):
        try:
            return self.get_single_item().get_current_signature()
        except Exception:
            return ''

    def get_current_signature_normalized(self):
        try:
            single_item = self.get_single_item()
        except Exception:
            return ''

        signature = single_item.signatures.filter(status = BaseSignature.Status.CURRENT).first()
        if signature:
            return re.sub(r'[^A-Za-z0-9]', '', signature.signature or '').lower()
        return ''


class Publication(models.Model):
    manifestation = models.ForeignKey(
            'Manifestation',
            on_delete = models.CASCADE,
            related_name = 'publications'
        )
    publisher = models.ForeignKey(
            'dmad.Corporation',
            related_name = 'published_manifestations',
            null = True,
            on_delete = models.SET_NULL
        )
    places = models.ManyToManyField(
            'dmad.Place',
            through = 'PublicationPlace',
            related_name = 'published_manifestations'
        )


class PublicationPlace(DocumentationStatusMixin, models.Model):
    publication = models.ForeignKey(
            'Publication',
            on_delete = models.CASCADE,
            related_name = 'place_relations'
        )
    place = models.ForeignKey(
            'dmad.Place',
            on_delete = models.SET_NULL,
            related_name = 'publications',
            null = True
        )


class ManifestationPlace(BasePlaceRelation):
    manifestation = models.ForeignKey(
            'Manifestation',
            on_delete = models.CASCADE
        )


class ManifestationTitle(models.Model):
    title = models.TextField(
            null=True,
            blank=True,
            verbose_name = _('diplomatic title')
        )
    title_type = models.CharField(
            max_length = 2,
            choices = TitleTypes,
            default = None,
            null = True,
            blank = True,
            verbose_name = _('title type')
        )
    manifestation = models.ForeignKey(
            'Manifestation',
            on_delete=models.CASCADE,
            related_name='titles',
        )
    printed = models.BooleanField(
            default=False
        )

    def render_handwritings(self):
        return ', '.join(handwriting.__str__() for handwriting in self.handwritings.all())

    def render_first_writer(self):
        if self.handwritings.count() and self.handwritings.first().writer:
            return f'({self.handwritings.first().writer.get_default_name()})'
        return ''

    def render_summary(self):
        if (title_type := self.get_title_type_display()):
            title_type += ':'
        else:
            title_type = ''

        title = self.title or _('<< new title >>')

        return f'{title_type} {title} {self.render_first_writer()}'


class ManifestationBib(BaseBib):
    manifestation = models.ForeignKey(
        'Manifestation',
        on_delete=models.CASCADE,
        related_name='bib_set'
    )


class RelatedManifestation(RelatedEntity):
    class Label(models.TextChoices):
        STITCH_TEMPLATE = 'SD', _('is stitch template (as documented)')
        STITCH_TEMPLATE_INFERRED = 'SI', _('is stitch template (inferred)')
        RELATED = 'R', _('is related to')
        DERIVATIVE = 'D', _('is derivative of')

    source_manifestation = models.ForeignKey(
            'Manifestation',
            on_delete=models.CASCADE,
            related_name="source_manifestation_of"
        )
    target_manifestation = models.ForeignKey(
            'Manifestation',
            on_delete=models.CASCADE,
            related_name="target_manifestation_of"
        )
    label = models.CharField(
            max_length=2,
            choices=Label,
            verbose_name = _('label'),
            null = True
        )
    order = models.IntegerField(
            default = 0
        )


class ManifestationTitleHandwriting(BaseHandwriting):
    manifestation_title = models.ForeignKey(
            'ManifestationTitle',
            related_name = 'handwritings',
            on_delete = models.CASCADE
        )


class ManifestationPersonDedication(BasePersonDedication):
    manifestation = models.ForeignKey(
            'Manifestation',
            on_delete = models.CASCADE,
            related_name = 'manifestation_person_dedications'
        )


class ManifestationCorporationDedication(BaseCorporationDedication):
    manifestation = models.ForeignKey(
            'Manifestation',
            on_delete = models.CASCADE,
            related_name = 'manifestation_corporation_dedications'
        )
