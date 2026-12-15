from .base import *
from dmrism.models.base import BaseBib
from django.core.exceptions import ValidationError
from django.db import models
from django.db import transaction
from django.db.models import Q, UniqueConstraint, F
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from liszt_util.models import Sortable
from liszt_util.tools import pad_numbers


class Item(Sortable, WemiBaseClass, TrackedModel):
    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['manifestation'],
                condition=models.Q(is_template=True),
                name='unique_template_item_per_manifestation'
            )
        ]
        ordering = ['-needs_review', 'manifestation', 'order_index']
        unique_together = ('manifestation', 'order_index')

    class SourceType(models.TextChoices):
        PROOF_COPY = 'PRC', _('proof copy')
        ANNOTATED_PROOF_COPY = 'APC', _('annotated proof copy')
        MODIFIED_PRINT = 'MPR', _('modified print')

    class Edition(models.TextChoices):
        FIRST_EDITION = '1', _('first issue')
        FOLLOWING_EDITION = 'F', _('following issue')

    # denormalized textfield holding signature
    sorting_key = models.TextField(
            default = ''
        )
    source_type = models.CharField(
            max_length = 3,
            choices = SourceType,
            default = None,
            null = True,
            blank = True,
            verbose_name = _('source type')
        )
    rism_id = models.CharField(
            max_length=20,
            null = True,
            blank = True,
            verbose_name = _('RISM id')
        )
    manifestation = models.ForeignKey(
            'Manifestation',
            on_delete = models.CASCADE,
            related_name = 'items',
        )
    date_diplomatic = models.TextField(
            blank = True,
            null = True,
            verbose_name = _('diplomatic date')
        )
    private_history_comment = models.TextField(
            blank = True,
            null = True,
            verbose_name = _('private dedication comment')
        )
    private_dedication_comment = models.TextField(
            blank = True,
            null = True,
            verbose_name = _('private dedication comment')
        )
    private_provenance_comment = models.TextField(
            blank = True,
            null = True,
            verbose_name = _('private provenance comment')
        )
    public_provenance_comment = models.TextField(
            blank = True,
            null = True,
            verbose_name = _('public provenance comment')
        )
    is_template = models.BooleanField(default=False)
    extent = models.TextField(
            blank = True,
            null = True,
            verbose_name = _('extent')
        )
    measure = models.TextField(
            blank = True,
            null = True,
            verbose_name = _('measure')
        )
    private_manuscript_comment = models.TextField(
            blank = True,
            null = True,
            verbose_name = _('private manuscript comment')
        )
    taken_information = models.TextField(
            blank = True,
            null = True,
            verbose_name = _('taken information')
        )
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
    is_incomplete = models.BooleanField(
            default = False,
            verbose_name = _('is incomplete')
        )
    # function
    album_page = models.BooleanField(
            default = False,
            verbose_name = _('album page')
        )
    performance_material = models.BooleanField(
            default = False,
            verbose_name = _('performance material')
        )
    correction_sheet = models.BooleanField(
            default = False,
            verbose_name = _('correction sheet')
        )
    stitch_template = models.BooleanField(
            default = False,
            verbose_name = _('stitch template')
        )
    dedication_item = models.BooleanField(
            default = False,
            verbose_name = _('dedication item')
        )
    hand_copy = models.BooleanField(
            default = False,
            verbose_name = _('hand copy')
        )
    period = models.OneToOneField(
            'dmad.Period',
            on_delete = models.SET_NULL,
            null = True,
            blank = True,
        )
    edition = models.CharField(
            max_length = 10,
            choices = Edition,
            default = None,
            verbose_name = _('edition'),
            null = True,
            blank = True
        )
    places = models.ManyToManyField(
            'dmad.Place',
            through = 'ItemPlace'
        )

    _group_field_names = ['manifestation']

    def get_copy(self, manifestation):
        copy = Item.objects.create(
                rism_id = self.rism_id,
                manifestation = manifestation,
                is_template = self.is_template,
                extent = self.extent,
                measure = self.measure,
                taken_information = self.taken_information,
                public_provenance_comment = self.public_provenance_comment,
                private_manuscript_comment = self.private_manuscript_comment,
                private_dedication_comment = self.private_dedication_comment,
                private_provenance_comment = self.private_provenance_comment,
                private_history_comment = self.private_history_comment,
                date_diplomatic = self.date_diplomatic,
                album_page = self.album_page,
                source_type = self.source_type,
                performance_material = self.performance_material,
                correction_sheet = self.correction_sheet,
                stitch_template = self.stitch_template,
                dedication_item = self.dedication_item,
                hand_copy = self.hand_copy,
                is_lyrics = self.is_lyrics,
                is_program = self.is_program,
                is_explanation = self.is_explanation,
                is_incomplete = self.is_incomplete,
                edition = self.edition,
                period = self.period.get_copy() if self.period else None,
            )
        for signature in self.signatures.all():
            ItemSignature.objects.create(
                    item = copy,
                    library = signature.library,
                    status = signature.status,
                    signature = signature.signature
                )
        for digital_copy in self.digital_copies.all():
            ItemDigitalCopy.objects.create(
                    url = digital_copy.url,
                    link_type = digital_copy.link_type,
                    item = copy
                )

        return copy

    def render_handwritings(self):
        return ', '.join(handwriting.__str__() for handwriting in self.handwritings)

    def __str__(self):
        if self.manifestation.is_singleton:
            return self.manifestation.__str__()
        return self.render_title()

    @property
    def title_suffix(self):
        return f'({self.get_source_type_display()})'

    @property
    def title_body(self):
        return self.manifestation.render_title_body()

    @property
    def title_prefix(self):
        return self.mark_needs_review(self.get_current_signature())

    def render_title(self):
        return ' '.join([
                self.title_prefix,
                self.title_body,
                self.title_suffix
            ])

    def get_siblings(self):
        return self.manifestation.items.exclude(id = self.id)

    def get_pref_title(self):
        return self.__str__()

    def signature_with_former(self):
        former_string = ''
        if self.signatures.filter(status = BaseSignature.Status.FORMER):
            former_string = ', '.join(
                    former_signature.__str__() for
                    former_signature in
                    self.signatures.filter(status = BaseSignature.Status.FORMER)
                )
        return self.get_current_signature() + ', vormalig ' + former_string

    def get_current_signature(self):
        return next(self.signatures.filter(status = BaseSignature.Status.CURRENT).iterator(), 'ohne Signatur').__str__()

    def current_signature(self):
        return self.signatures.filter(status=BaseSignature.Status.CURRENT).first()

    def move_to_manifestation(self, target_manifestation):
        if self.manifestation == target_manifestation:
            return self.manifestation

        if target_manifestation.is_singleton and target_manifestation.items.exists():
            raise ValidationError("Ziel-Manifestation ist ein Singleton und hat bereits ein Item.")

        with transaction.atomic():
            old_manifestation = self.manifestation
            old_order_index = self.order_index

            # Neuen order index berechnen
            max_idx = Item.objects.filter(manifestation=target_manifestation).aggregate(
                models.Max('order_index'))['order_index__max']
            new_index = (max_idx + 1) if max_idx is not None else 0

            # Item verschieben und unique constraints umgehen
            Item.objects.filter(pk=self.pk).update(
                manifestation=target_manifestation,
                order_index=new_index,
                is_template=False
            )

            # Lücke in der alten Manifestation schließen
            Item.objects.filter(
                manifestation=old_manifestation,
                order_index__gt=old_order_index
            ).update(order_index=F('order_index') - 1)

            # Sicherheitshalber das item nochmal aus der DB laden
            self.refresh_from_db()

        return old_manifestation

    def save(self, *args, **kwargs):
        if self.pk and self.signatures.filter(status = ItemSignature.Status.CURRENT).count():
            current_signature = self.signatures.get(status = ItemSignature.Status.CURRENT)
            if (library := current_signature.library) and (siglum := library.siglum):
                self.sorting_key = siglum + pad_numbers(current_signature.signature, 9)

            if self.manifestation.is_singleton:
                self.manifestation.sorting_key = self.sorting_key
                self.manifestation.save()

        if self.manifestation.is_singleton:
            other_items_exists = Item.objects.filter(
                manifestation=self.manifestation
            ).exclude(pk=self.pk).exists()
            if other_items_exists:
                raise ValidationError("Cannot add another item to a singleton manifestation.")

        super().save(*args, **kwargs)


class ItemPlace(BasePlaceRelation):
    item = models.ForeignKey(
            'Item',
            on_delete = models.CASCADE
        )


class Library(models.Model):
    class Meta:
        ordering = ['siglum', 'name']

    name = models.CharField(
            unique=True,
            max_length=100,
            null = True,
            blank = True,
            verbose_name = _('name')
        )
    siglum = models.CharField(
            unique=True,
            max_length=20,
            null = True,
            blank = True,
            verbose_name = _('siglum')
        )
    corporation = models.ForeignKey(
            'dmad.Corporation',
            on_delete = models.SET_NULL,
            related_name = '%(class)s',
            null = True,
            blank = True,
            verbose_name = _('corporation')
        )

    @property
    def title_body(self):
        return self.name

    def get_absolute_url(self):
        return reverse('edwoca:library_update', kwargs = {'pk' : self.id})

    def __str__(self):
        if self.siglum:
            if self.name:
                return f"{self.siglum} {self.name}"
            return self.siglum
        if self.name:
            return self.name
        return ''


class BaseSignature(models.Model):
    class Meta:
        abstract = True

    class Status(models.TextChoices):
        CURRENT = 'C', _('Current')
        FORMER = 'F', _('Former')

    library = models.ForeignKey(
            'dmrism.Library',
            on_delete = models.SET_NULL,
            related_name = '%(class)s',
            null = True,
            blank = True,
            verbose_name = _('holding institution')
        )
    signature = models.CharField(
            max_length=200,
            blank = True,
            verbose_name = _('signature'),
            default = ''
        )
    status = models.CharField(
            max_length=1,
            choices=Status,
            default=Status.CURRENT,
            verbose_name = _('status')
        )

    def __str__(self):
        without_signature = _('without signature')

        if self.library:
            if self.library.siglum:
                return f'{self.library.siglum} {self.signature or without_signature}'
            return f'[{self.library.name}] {self.signature or without_signature}'
        else:
            institution = _('<< institution >>')
            return f'{institution} {self.signature or without_signature}'


class ItemSignature(BaseSignature):
    item = models.ForeignKey(
            'Item',
            on_delete = models.CASCADE,
            related_name = 'signatures',
            null = True
        )

    class Meta:
        constraints = [
            UniqueConstraint(
                fields=['item'],
                condition=Q(status='C'),
                name='unique_current_item_signature'
            )
        ]


class RelatedItem(RelatedEntity):
    source_item = models.ForeignKey(
            'Item',
            on_delete=models.CASCADE,
            related_name="source_item_of"
        )
    target_item = models.ForeignKey(
            'Item',
            on_delete=models.CASCADE,
            related_name="target_item_of"
        )


class ItemContributor(BaseContributor):
    item = models.ForeignKey(
        'Item',
        on_delete=models.CASCADE,
        related_name='contributor_relations'
    )


class BaseProvenanceStation(models.Model):
    class Meta:
        abstract = True

    class PeriodStatus(models.TextChoices):
        ACQUISITION = 'acq', _('acquisition')
        DISPOSITION = 'dis', _('disposition')
        OWNERSHIP = 'own', _('ownership')


class PersonProvenanceStation(models.Model):
    item = models.ForeignKey(
            'Item',
            on_delete = models.CASCADE,
            related_name = 'person_provenance_stations'
        )
    owner = models.ManyToManyField(
            'dmad.Person',
            related_name = 'provenance_stations'
        )
    bib = models.ManyToManyField(
            'bib.ZotItem',
            related_name = 'person_provenance_stations',
            through = 'PersonProvenanceStationBib'
        )
    period = models.ForeignKey(
            'dmad.Period',
            on_delete = models.SET_NULL,
            blank = True,
            null = True,
            related_name = 'person_provenance_stations'
        )
    period_status = models.CharField(
            max_length = 3,
            choices = BaseProvenanceStation.PeriodStatus,
            default = BaseProvenanceStation.PeriodStatus.OWNERSHIP,
            verbose_name = _('period status'),
            blank = True,
            null = True
        )

    def __str__(self):
        if len(self.owner.all()) > 1:
            owner_string = str(self.owner.first()) + _(' et al.')
        elif len(self.owner.all()) == 1:
            owner_string = str(self.owner.first())
        else:
            return str(_('<< new provenance station >>'))
        period_string = self.period or _('no year')
        return f'{str(owner_string)} ({str(period_string)})'


class CorporationProvenanceStation(models.Model):
    item = models.ForeignKey(
            'Item',
            on_delete = models.CASCADE,
            related_name = 'corporation_provenance_stations'
        )
    owner = models.ForeignKey(
            'dmad.Corporation',
            on_delete = models.CASCADE,
            related_name = 'provenance_stations',
            null = True
        )
    bib = models.ManyToManyField(
            'bib.ZotItem',
            related_name = 'corporation_provenance_stations',
            through = 'CorporationProvenanceStationBib'
        )
    period = models.ForeignKey(
            'dmad.Period',
            on_delete = models.SET_NULL,
            blank = True,
            null = True,
            related_name = 'corporation_provenance_stations'
            )
    period_status = models.CharField(
            max_length = 3,
            choices = BaseProvenanceStation.PeriodStatus,
            default = BaseProvenanceStation.PeriodStatus.OWNERSHIP,
            verbose_name = _('period status'),
            blank = True,
            null = True
        )

    def __str__(self):
        if not self.owner:
            return str(_('<< new provenance station >>'))
        period_string = self.period or 'ohne Zeitraum'
        return f'{str(self.owner)} ({str(period_string)})'


class PersonProvenanceStationBib(BaseBib):
    person_provenance_station = models.ForeignKey(
            'PersonProvenanceStation',
            on_delete = models.CASCADE,
            related_name = 'bib_set'
        )


class CorporationProvenanceStationBib(BaseBib):
    corporation_provenance_station = models.ForeignKey(
            'CorporationProvenanceStation',
            on_delete = models.CASCADE,
            related_name = 'bib_set'
        )


class BaseDigitalCopy(models.Model):
    class Meta:
        abstract = True

    class LinkType(models.TextChoices):
        DIGITIZED = 'Dig', _('Digitized')
        IIIF_MANIFEST = 'IIIF', _('IIIF Manifest')
        PRIVATE = 'Prv', _('Private')
        WORKING = 'Wor', _('Working copy')

        def parse(string):
            if 'iiif' in string:
                return BaseDigitalCopy.LinkType.IIIF_MANIFEST
            if 'digitized' in string:
                return BaseDigitalCopy.LinkType.DIGITIZED
            return None

    url = models.URLField(verbose_name = _('URL'), blank = True)
    link_type = models.TextField(
            max_length = 20,
            null = True,
            blank = True,
            choices=LinkType,
            default=LinkType.DIGITIZED,
            verbose_name = _('link type')
        )


class ItemDigitalCopy(BaseDigitalCopy):
    item = models.ForeignKey(
            'Item',
            on_delete = models.CASCADE,
            related_name = 'digital_copies'
        )


class ItemHandwriting(BaseHandwriting):
    item = models.ForeignKey(
            'item',
            related_name = 'handwritings',
            on_delete = models.CASCADE
        )


class ItemPersonDedication(BasePersonDedication):
    item = models.ForeignKey(
            'Item',
            on_delete = models.CASCADE
        )


class ItemCorporationDedication(BaseCorporationDedication):
    item = models.ForeignKey(
            'Item',
            on_delete = models.CASCADE
        )


class BaseProvenanceStationWebReference(models.Model):
    class Meta:
        abstract = True

    url = models.URLField(
            verbose_name = _('URL'),
            blank = True,
            null = True
        )
    comment = models.TextField(
            blank = True,
            null = True,
            verbose_name = _('web reference comment')
        )


class PersonProvenanceStationWebReference(BaseProvenanceStationWebReference):
    person_provenance_station = models.ForeignKey(
            'PersonProvenanceStation',
            on_delete = models.CASCADE,
            related_name = 'web_references'
        )


class CorporationProvenanceStationWebReference(BaseProvenanceStationWebReference):
    corporation_provenance_station = models.ForeignKey(
            'CorporationProvenanceStation',
            on_delete = models.CASCADE,
            related_name = 'web_references'
        )


class ItemBib(BaseBib):
    item = models.ForeignKey(
            'item',
            on_delete = models.CASCADE,
            related_name = 'bib_set'
        )


class Annotation(models.Model):
    collection_component = models.ForeignKey(
            'RelatedExpression',
            on_delete = models.SET_NULL,
            null = True,
            related_name = 'annotations'
        )
    item = models.ForeignKey(
            'Item',
            on_delete = models.CASCADE,
            related_name = 'annotations'
        )
    is_correction = models.BooleanField(
            default = False,
            verbose_name = _('correction')
        )
    is_ownership_note = models.BooleanField(
            default = False,
            verbose_name = _('ownership note')
        )
    is_date_note = models.BooleanField(
            default = False,
            verbose_name = _('date note')
        )
    is_dedication = models.BooleanField(
            default = False,
            verbose_name = _('dedication')
        )
    is_addition = models.BooleanField(
            default = False,
            verbose_name = _('addition')
        )
    is_note = models.BooleanField(
            default = False,
            verbose_name = _('note')
        )
    is_title = models.BooleanField(
            default = False,
            verbose_name = _('title')
        )
    description_title_correction = models.TextField(
            blank = True,
            null = True,
            verbose_name = _('description of title correction')
        )

    def get_annotation_type(self):
        return ', '.join(
                str(getattr(Annotation, field).field.verbose_name)
                for field
                in [
                    'is_ownership_note',
                    'is_date_note',
                    'is_correction',
                    'is_addition',
                    'is_note',
                    'is_title',
                    'is_dedication'
                ]
                if getattr(self, field)
            )

    def render_annotation_type(self):
        if comma_sep_type := self.get_annotation_type():
            return f' ({comma_sep_type})'
        return ''

    def render_handwriting(self):
        if handwriting := self.handwritings.first():
            if handwriting.writer:
                if handwriting.dubious_writer:
                    return f'[{handwriting.writer.__str__()}]'
                return handwriting.writer.__str__()
            return _('<writer>')
        return _('<handwriting>')

    def __str__(self):
        return self.render_handwriting() + self.render_annotation_type()


class AnnotationHandwriting(BaseHandwriting):
    annotation = models.ForeignKey(
            'Annotation',
            on_delete = models.CASCADE,
            related_name = 'handwritings'
        )
