from .base import *
from django.db import models
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from dmad_on_django.models import Status
from dmrism.models import BaseContributor, BaseBib, BasePersonDedication, BaseCorporationDedication
from dmrism.models.base import TrackedModel


class Work(WeBaseClass, TrackedModel):
    class Meta:
        ordering = ['work_catalog_number']

    class BaseOfStandardization(models.TextChoices):
        MGG = 'MGG', _('MGG')
        NEW_GROVE = 'NG', _('New Grove')
        NLA = 'NLA', _('NLA')

    class Label(models.TextChoices):
        IS_PART_OF = 'PA', _('is part of'),

    # probably only for expression
    gnd_id = models.CharField(
            max_length=20,
            unique=True,
            null=True,
            blank=True
        )
    work_catalog_number = models.CharField(
            max_length=20,
            unique=True,
            null=True,
            blank=True
        )
    related_work = models.ManyToManyField(
            'Work',
            through='ReferenceWork'
        )
    history = models.TextField(
            null = True,
            blank = True
        )
    contributors = models.ManyToManyField(
            'dmad.Person',
            through = 'WorkContributor'
        )
    bib = models.ManyToManyField(
            'bib.ZotItem',
            through = 'WorkBib'
        )
    private_head_comment = models.TextField(
            blank = True,
            null = True,
            verbose_name = _('private head comment')
        )
    working_title = models.TextField(
            blank = True,
            null = True,
            verbose_name = _('working title')
        )
    preferred_title = models.TextField(
            blank = True,
            null = True,
            verbose_name = _('preferred title')
        )
    private_relations_comment = models.TextField(
            blank = True,
            null = True,
            verbose_name = _('private title comment')
        )
    private_title_comment = models.TextField(
            blank = True,
            null = True,
            verbose_name = _('private title comment')
        )
    private_reference_comment = models.TextField(
            blank = True,
            null = True,
            verbose_name = _('private reference comment')
        )
    private_performances_comment = models.TextField(
            blank = True,
            null = True,
            verbose_name = _('private performances comment')
        )
    private_creation_comment = models.TextField(
            blank = True,
            null = True,
            verbose_name = _('private creation comment')
        )
    parent_work = models.ForeignKey(
            'Work',
            on_delete=models.SET_NULL,
            null = True,
            related_name='child_works'
        )
    base_of_standardization = models.CharField(
            max_length = 4,
            choices = BaseOfStandardization,
            default = None,
            null = True
        )
    reference_works = models.ManyToManyField(
            'dmad.Work',
            through='ReferenceWork',
            related_name = 'referencing_works'
        )
    reference_corporations = models.ManyToManyField(
            'dmad.Corporation',
            through='ReferenceCorporation',
            related_name = 'referencing_corporations'
        )
    reference_places = models.ManyToManyField(
            'dmad.Place',
            through='ReferencePlace',
            related_name = 'referencing_places'
        )
    reference_subject_terms = models.ManyToManyField(
            'dmad.SubjectTerm',
            through='ReferenceSubjectTerm',
            related_name = 'referencing_subject_terms'
        )
    reference_persons = models.ManyToManyField(
            'dmad.Person',
            through='ReferencePerson',
            related_name = 'referencing_persons'
        )
    # has to be created automatically
    period = models.OneToOneField(
            'dmad.Period',
            on_delete = models.SET_NULL,
            null = True
        )
    place_of_creation = models.ForeignKey(
            'dmad.Place',
            on_delete = models.SET_NULL,
            null = True
        )
    creation_description = models.TextField(
            null = True,
            blank = True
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

    def __str__(self):
        return self.working_title or "< ohne Titel >"

    @property
    def title_body(self):
        return self.working_title

    def to_mei(self):
        work = ET.Element('work')

        for title in self.titles.all():
            work.append(title.to_mei())

        gnd_id = ET.Element('identifier')
        gnd_id.attrib['label'] = 'GND'
        gnd_id.text = self.gnd_id

        work_catalog_number = ET.Element('identifier')
        work_catalog_number.attrib['label'] = 'LQWV'
        work_catalog_number.text = self.work_catalog_number

        history = ET.Element('history')
        history.text = self.history

        contributors = ET.Element('contributor')
        for contributor in self.contributors.all():
            contributors.append(contributor)

        work.append(gnd_id)
        work.append(work_catalog_number)
        work.append(history)

        return work


class WorkForeignCatalogNumber(BaseForeignCatalogNumber):
    work = models.ForeignKey(
        'Work',
        on_delete = models.CASCADE,
        related_name = 'foreign_catalog_numbers'
    )


class AlternativeWorkTitle(models.Model):
    class TitleType(models.TextChoices):
        SUBTITLE = 'SB', _('subtitle'),
        POPULAR_TITLE = 'PP', _('popular title')
        SHORT_TITLE = 'ST', _('short title')
        OTHER_LANGUAGE = 'OL', _('other language')

    work = models.ForeignKey(
        'Work',
        on_delete = models.CASCADE,
        related_name = 'alternative_titles'
    )
    title = models.TextField(
        null = True,
        blank = True,
        verbose_name = 'title'
    )
    title_type = models.CharField(
        max_length = 2,
        null = True,
        blank = True,
        choices = TitleType,
        default = None
    )


class ReferenceWork(models.Model):
    class ReferenceType(models.TextChoices):
        INSPIRED = 'IN', _('inspired')
        FREE_ADAPTATION = 'FA', _('free adaptation')
        REVISION = 'RV', _('revision')
        ADAPTATION = 'AD', _('adaptation')
        IMITATION = 'IM', _('imitation')
        TRANSFORMATION = 'TR', _('transformation')
        ARRANGEMENT = 'AR', _('arrangement')
        EXCERPT = 'EX', _('excerpt')

    work = models.ForeignKey(
        'Work',
        on_delete=models.CASCADE,
        related_name = 'reference_work_relations'
    )
    reference_work = models.ForeignKey(
        'dmad.Work',
        on_delete=models.SET_NULL,
        null = True,
        related_name = 'referencing_work_relations'
    )
    reference_type = models.CharField(
        max_length = 2,
        choices = ReferenceType,
        default = ReferenceType.INSPIRED
    )


class ReferencePerson(models.Model):

    work = models.ForeignKey(
        'Work',
        on_delete=models.CASCADE,
        related_name = 'reference_person_relations'
    )
    reference_person = models.ForeignKey(
        'dmad.Person',
        on_delete=models.SET_NULL,
        null = True,
        related_name = 'referencing_work_relations'
    )


class ReferenceCorporation(models.Model):

    work = models.ForeignKey(
        'Work',
        on_delete=models.CASCADE,
        related_name = 'reference_corporation_relations'
    )
    reference_corporation = models.ForeignKey(
        'dmad.Corporation',
        on_delete=models.SET_NULL,
        null = True,
        related_name = 'referencing_work_relations'
    )


class ReferencePlace(models.Model):

    work = models.ForeignKey(
        'Work',
        on_delete=models.CASCADE,
        related_name = 'reference_place_relations'
    )
    reference_place = models.ForeignKey(
        'dmad.Place',
        on_delete=models.SET_NULL,
        null = True,
        related_name = 'referencing_work_relations'
    )


class ReferenceSubjectTerm(models.Model):

    work = models.ForeignKey(
        'Work',
        on_delete=models.CASCADE,
        related_name = 'reference_subject_term_relations'
    )
    reference_subject_term = models.ForeignKey(
        'dmad.SubjectTerm',
        on_delete=models.SET_NULL,
        null = True,
        related_name = 'referencing_work_relations'
    )


class WorkContributor(BaseContributor):
    work = models.ForeignKey(
        'Work',
        on_delete=models.CASCADE,
        related_name='contributor_relations'
    )


class WorkBib(BaseBib):
    work = models.ForeignKey(
        'Work',
        on_delete=models.CASCADE,
        related_name='bib_set'
    )


class WorkTitle(WemiTitle):
    work = models.ForeignKey('Work', on_delete=models.CASCADE, related_name='titles')


class WorkPersonDedication(BasePersonDedication):
    work = models.ForeignKey(
            'Work',
            on_delete = models.CASCADE
        )


class WorkCorporationDedication(BaseCorporationDedication):
    work = models.ForeignKey(
            'Work',
            on_delete = models.CASCADE
        )
