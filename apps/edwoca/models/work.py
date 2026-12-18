from .base import *
from .reference import (
    BaseReferenceWork,
    BaseReferencePerson,
    BaseReferenceCorporation,
    BaseReferencePlace,
    BaseReferenceSubjectTerm,
)
from django.db import models
from django.utils.translation import gettext_lazy as _
from dmrism.models import BaseContributor, BaseBib, BasePersonDedication, BaseCorporationDedication
from dmrism.models.base import TrackedModel
from xml.etree import ElementTree as ET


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
            blank=True,
            verbose_name = _('GND number')
        )
    work_catalog_number = models.CharField(
            max_length=20,
            unique=True,
            null=True,
            blank=True,
            verbose_name = _('work catalog number')
        )
    related_work = models.ManyToManyField(
            'Work',
            through='ReferenceWork'
        )
    history = models.TextField(
            null = True,
            blank = True,
            verbose_name = _('creation history')
        )
    events = models.ManyToManyField(
            'Event',
            blank = True,
            related_name = 'works',
            verbose_name = _('events')
        )
    contributors = models.ManyToManyField(
            'dmad.Person',
            through = 'WorkContributor'
        )
    corporation_contributors = models.ManyToManyField(
            'dmad.Corporation',
            through = 'WorkContributor',
            related_name = 'contributing_works'
        )
    genres = models.ManyToManyField(
            'dmont.Genre',
            blank = True,
            related_name = 'works',
            verbose_name = _('genres')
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
            verbose_name = _('internal comment')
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
            'dmont.Work',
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
        for contributor in self.contributor_relations.all():
            contributors.append(contributor.to_mei())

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


class ReferenceWork(BaseReferenceWork):
    work = models.ForeignKey(
        'Work',
        on_delete=models.CASCADE,
        related_name = 'reference_work_relations'
    )
    reference_work = models.ForeignKey(
        'dmont.Work',
        on_delete=models.SET_NULL,
        null = True,
        related_name = 'referencing_work_relations'
    )


class ReferencePerson(BaseReferencePerson):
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


class ReferenceCorporation(BaseReferenceCorporation):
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


class ReferencePlace(BaseReferencePlace):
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


class ReferenceSubjectTerm(BaseReferenceSubjectTerm):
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
    person = models.ForeignKey(
        'dmad.Person',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='%(class)s_set'
    )
    corporation = models.ForeignKey(
        'dmad.Corporation',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='work_contributor_relations'
    )
    work = models.ForeignKey(
        'Work',
        on_delete=models.CASCADE,
        related_name='contributor_relations'
    )

    @property
    def contributor(self):
        return self.person or self.corporation

    def __str__(self):
        return f'{self.contributor} ({self.get_role_display()})'

    def to_mei(self):
        if self.person:
            return super().to_mei()

        contributor = ET.Element('corpName')
        contributor.attrib['role'] = self.role
        contributor.attrib['auth'] = 'GND'
        contributor.attrib['auth.uri'] = 'd-nb.info/gnd'
        contributor.attrib['codedval'] = self.corporation.gnd_id
        contributor.text = self.corporation.get_default_name()

        return contributor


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
