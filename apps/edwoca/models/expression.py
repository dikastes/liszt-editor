from .base import *
from .reference import (
    BaseReferenceWork,
    BaseReferencePerson,
    BaseReferenceCorporation,
    BaseReferencePlace,
    BaseReferenceSubjectTerm,
)
from django.db import models
from django.db.models import Max
from django.utils.translation import gettext_lazy as _
from liszt_util.models import Sortable
from dmrism.models import BaseContributor, RelatedEntity, BasePersonDedication, BaseCorporationDedication
from dmrism.models.base import TrackedModel
from .work import Work
from dmont.models import Note as DmontNote

class Expression(Sortable, WeBaseClass, TrackedModel):
    class Condition(models.TextChoices):
        FRAGMENTARY = 'FR', _('fragmentary')
        VIRTUAL = 'VI', _('virtual')
        NOT_TRANSMITTED = 'NT', _('not transmitted')

    working_title = models.TextField(
            blank = True,
            null = True,
            verbose_name = _('working title')
        )
    base_of_standardization = models.CharField(
            max_length = 4,
            choices = Work.BaseOfStandardization,
            default = None,
            null = True
        )
    work_catalog_number = models.CharField(
            max_length=20,
            unique=True,
            null=True,
            blank=True,
            verbose_name=_('work catalog number')
        )
    opus_number = models.TextField(
            max_length = 10,
            null = True,
            blank = True,
            verbose_name = _('opus number')
        )
    condition = models.CharField(
            max_length = 2,
            choices = Condition.choices,
            default = None,
            null = True,
            blank = True,
            verbose_name = _('condition')
        )
    incipit_music = models.TextField(
        verbose_name=_('incipit music')
    )
    incipit_text = models.TextField(
        verbose_name=_('incipit text')
    )
    period = models.OneToOneField(
            'dmad.Period',
            on_delete=models.SET_NULL,
            null = True,
            blank = True,
            related_name = 'expression'
        )
    period_comment = models.TextField(
        verbose_name=_('period comment')
    )
    history = models.TextField(
        verbose_name=_('creation history'),
        null = True,
        blank = True
    )
    events = models.ManyToManyField(
        'Event',
        blank = True,
        related_name = 'expressions',
        verbose_name = _('events')
    )
    private_creation_comment = models.TextField(
        verbose_name = _('internal comment'),
        null = True,
        blank = True
    )
    contributors = models.ManyToManyField(
            'dmad.Person',
            through = 'ExpressionContributor'
        )
    work = models.ForeignKey(
            'Work',
            on_delete=models.CASCADE,
            null=True,
            blank=True,
            related_name='expressions'
        )
    related_expressions = models.ManyToManyField(
            'Expression',
            through='RelatedExpression'
        )
    reference_works = models.ManyToManyField(
            'dmont.Work',
            through='ExpressionReferenceWork',
            related_name = 'referencing_expressions'
        )
    reference_corporations = models.ManyToManyField(
            'dmad.Corporation',
            through='ExpressionReferenceCorporation',
            related_name = 'referencing_expressions'
        )
    reference_places = models.ManyToManyField(
            'dmad.Place',
            through='ExpressionReferencePlace',
            related_name = 'referencing_expressions'
        )
    reference_subject_terms = models.ManyToManyField(
            'dmad.SubjectTerm',
            through='ExpressionReferenceSubjectTerm',
            related_name = 'referencing_expressions'
        )
    reference_persons = models.ManyToManyField(
            'dmad.Person',
            through='ExpressionReferencePerson',
            related_name = 'referencing_expressions'
        )
    manifestations = models.ManyToManyField(
            'Manifestation',
            related_name = 'expressions'
        )
    private_relations_comment = models.TextField(
            blank = True,
            null = True,
            verbose_name = _('private relations comment')
        )
    private_reference_comment = models.TextField(
            blank = True,
            null = True,
            verbose_name = _('private reference comment')
        )
    private_head_comment = models.TextField(
            blank = True,
            null = True,
            verbose_name = _('private head comment')
        )
    private_title_comment = models.TextField(
            blank = True,
            null = True,
            verbose_name = _('private title comment')
        )
    private_comment = models.TextField(
            blank = True,
            null = True,
            verbose_name = _('private comment')
        )
    public_comment = models.TextField(
            blank = True,
            null = True,
            verbose_name = _('public comment')
        )

    _group_field_names = ['work']

    @property
    def title_prefix(self):
        return ''

    @property
    def title_body(self):
        return self.working_title or "<< ohne Titel >>"

    @property
    def title_suffix(self):
        return ''

    def __str__(self):
        return ' '.join(filter(None, [
            self.title_prefix,
            self.title_body,
            self.title_suffix,
        ]))

    def save(self, *args, **kwargs):

        if self.pk is None:
            max_index = (
                Expression.objects
                .filter(work=self.work)
                .aggregate(Max('order_index'))['order_index__max']
            )

            if max_index is not None:
                self.order_index = max_index+1
        super().save(*args, **kwargs)

    class Meta:
        ordering = ['work', 'order_index']
        unique_together = ('work', 'order_index')


class ExpressionForeignCatalogNumber(BaseForeignCatalogNumber):
    expression = models.ForeignKey(
        'Expression',
        on_delete = models.CASCADE,
        related_name = 'foreign_catalog_numbers'
    )

class ExpressionTitle(WemiTitle):
    expression = models.ForeignKey(
            'Expression',
            on_delete=models.CASCADE,
            related_name='titles'
        )


class RelatedExpression(RelatedEntity):
    class Label(models.TextChoices):
        IS_COMPONENT_OF = 'CP', _('is component of'),
        IS_PART_OF = 'PA', _('is part of'),
        IS_DERIVATIVE_OF = 'DE', _('is derivative of')
        IS_INCORPORATED_IN = 'IN', _('is incorporated in')
        HAS_ALTERNATIVE = 'AL', _('has alternative')

    label = models.CharField(
            max_length = 2,
            choices = Label,
            default = Label.IS_PART_OF,
            verbose_name = _('label')
            )
    source_expression = models.ForeignKey(
            'Expression',
            on_delete=models.CASCADE,
            related_name="source_expression_of"
        )
    target_expression = models.ForeignKey(
            'Expression',
            on_delete=models.CASCADE,
            related_name="target_expression_of"
        )


class ExpressionReferenceWork(BaseReferenceWork):
    expression = models.ForeignKey(
            'Expression',
            on_delete=models.CASCADE,
            related_name='reference_work_relations'
        )
    reference_work = models.ForeignKey(
            'dmont.Work',
            on_delete=models.SET_NULL,
            null=True,
            related_name='referencing_expression_relations'
        )


class ExpressionReferencePerson(BaseReferencePerson):
    expression = models.ForeignKey(
            'Expression',
            on_delete=models.CASCADE,
            related_name='reference_person_relations'
        )
    reference_person = models.ForeignKey(
            'dmad.Person',
            on_delete=models.SET_NULL,
            null=True,
            related_name='referencing_expression_relations'
        )


class ExpressionReferenceCorporation(BaseReferenceCorporation):
    expression = models.ForeignKey(
            'Expression',
            on_delete=models.CASCADE,
            related_name='reference_corporation_relations'
        )
    reference_corporation = models.ForeignKey(
            'dmad.Corporation',
            on_delete=models.SET_NULL,
            null=True,
            related_name='referencing_expression_relations'
        )


class ExpressionReferencePlace(BaseReferencePlace):
    expression = models.ForeignKey(
            'Expression',
            on_delete=models.CASCADE,
            related_name='reference_place_relations'
        )
    reference_place = models.ForeignKey(
            'dmad.Place',
            on_delete=models.SET_NULL,
            null=True,
            related_name='referencing_expression_relations'
        )


class ExpressionReferenceSubjectTerm(BaseReferenceSubjectTerm):
    expression = models.ForeignKey(
            'Expression',
            on_delete=models.CASCADE,
            related_name='reference_subject_term_relations'
        )
    reference_subject_term = models.ForeignKey(
            'dmad.SubjectTerm',
            on_delete=models.SET_NULL,
            null=True,
            related_name='referencing_expression_relations'
        )


class ExpressionContributor(BaseContributor):
    expression = models.ForeignKey(
        'Expression',
        on_delete=models.CASCADE,
        related_name='contributor_relations'
    )


class Metronom(models.Model):
    class Value(models.TextChoices):
        EIGHTH = '1/8', _('1/8')
        QUARTER = '1/4', _('1/4')
        DOTTED_QUARTER = '1/4.', _('1/4.')
        HALF = '1/2', _('1/2')
        DOTTED_HALF = '1/2.', _('1/2.')

    movement = models.OneToOneField(
            'Expression',
            on_delete=models.CASCADE,
            null=True,
            blank=True,
            related_name='metronom'
        )
    reference_value = models.CharField(
            max_length=4,
            choices=Value,
            default=Value.QUARTER,
            verbose_name=_('reference value')
        )
    bpm = models.IntegerField(
            null = True,
            blank = True,
            verbose_name=_('bpm')
        )


class Movement(models.Model):
    class NoteValue(models.TextChoices):
        WHOLE = 'whole', _('whole')
        HALF = 'half', _('half')
        QUARTER = 'quarter', _('quarter')
        EIGHTH = 'eighth', _('eighth')

    expression = models.ForeignKey(
            'Expression',
            on_delete=models.CASCADE,
            null=True,
            blank=True,
            related_name='movements'
        )
    title = models.CharField(
            max_length=100,
            unique=True,
            null=True,
            blank=True,
            verbose_name=_('title')
        )
    subtitle = models.CharField(
            max_length=100,
            null=True,
            blank=True,
            verbose_name=_('subtitle')
        )
    language = models.CharField(
            max_length = 15,
            choices = Language,
            default = None,
            null = True,
            blank = True,
            verbose_name = _('language')
        )
    textual_incipit = models.TextField(
            null = True,
            blank = True,
            verbose_name = _('textual incipit')
        )
    musical_incipit = models.TextField(
            null = True,
            blank = True,
            verbose_name = _('musical incipit')
        )
    tempo = models.CharField(
            max_length=10,
            unique=True,
            null=True,
            blank=True,
            verbose_name=_('tempo')
        )
    meter = models.CharField(
            max_length=10,
            unique=True,
            null=True,
            blank=True,
            verbose_name=_('meter')
        )
    metronome_note_value = models.CharField(
            max_length=10,
            choices=NoteValue.choices,
            null=True,
            blank=True,
            verbose_name=_('note value')
        )
    metronome_time_value = models.CharField(
            max_length=100,
            null=True,
            blank=True,
            verbose_name=_('time value')
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.pk and not hasattr(self, 'key'):
            self.key = Key.objects.create()


class Meter(models.Model):
    class Symbol(models.TextChoices):
        COMMON = 'common', _('common time')
        CUT = 'cut', _('cut time')

    movement = models.ForeignKey(
            Movement,
            on_delete=models.CASCADE,
            related_name='meters'
        )
    numerator = models.PositiveSmallIntegerField(
            default=0,
            blank=True,
            verbose_name=_('numerator')
        )
    denominator = models.PositiveSmallIntegerField(
            default=0,
            blank=True,
            verbose_name=_('denominator')
        )
    symbol = models.CharField(
            max_length=10,
            choices=Symbol,
            null=True,
            blank=True,
            verbose_name=_('symbol')
        )


class IndexNumber(models.Model):
    class Indexes(models.TextChoices):
        RAABE = 'RAABE', _('Raabe')
        MULLER = 'MULLER', _('Müller/Eckhardt')
        SEARLE = 'SEARLE', _('Searle')
        CHIAPPARI = 'CHIAPPARI', _('Chiappari')
        LQWV = 'LQWV', _('LQWV')

    expression = models.ForeignKey(
            'Expression',
            on_delete=models.CASCADE,
            null=True,
            blank=True,
            related_name='index_numbers'
        )
    index = models.CharField(
            max_length=10,
            choices=Indexes,
            default=Indexes.LQWV,
            verbose_name=_('index')
        )
    number = models.CharField(
            max_length=10,
            null=True,
            blank=True,
            verbose_name=_('number')
        )

    def __str__(self):
        return f"{self.index}: {self.number}"


class Key(models.Model):
    class Mode(models.TextChoices):
        MAJOR = 'MA', _('Major')
        MINOR = 'MI', _('Minor')

    Note = DmontNote

    class Acc(models.TextChoices):
        NULL = '', ''
        SHARP = '#', _('#')
        DOUBLE_SHARP = '##', _('##')
        FLAT = 'b', _('b')
        DOUBLE_FLAT = 'bb', _('bb')

    movement = models.OneToOneField(
            'Movement',
            on_delete=models.CASCADE,
            null = True,
            blank = True,
            related_name = 'key'
        )
    note = models.CharField(
            max_length=1,
            choices=Note,
            default=Note.C,
            verbose_name=_('musical note'),
            null = True
        )
    accidental = models.CharField(
            max_length=2,
            choices=Acc,
            default=Acc.NULL,
            verbose_name=_('accidental'),
            null = True
        )
    mode = models.CharField(
            max_length=2,
            choices=Mode,
            default=Mode.MAJOR,
            verbose_name=_('mode'),
            null = True
        )


class ExpressionPersonDedication(BasePersonDedication):
    expression = models.ForeignKey(
            'Expression',
            on_delete = models.CASCADE
        )


class ExpressionCorporationDedication(BaseCorporationDedication):
    expression = models.ForeignKey(
            'Expression',
            on_delete = models.CASCADE
        )
