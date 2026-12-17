from django.db import models
from django.utils.translation import gettext_lazy as _


class BaseReferenceWork(models.Model):
    class ReferenceType(models.TextChoices):
        INSPIRED = 'IN', _('inspired')
        FREE_ADAPTATION = 'FA', _('free adaptation')
        REVISION = 'RV', _('revision')
        ADAPTATION = 'AD', _('adaptation')
        IMITATION = 'IM', _('imitation')
        TRANSFORMATION = 'TR', _('transformation')
        ARRANGEMENT = 'AR', _('arrangement')
        EXCERPT = 'EX', _('excerpt')

    reference_work = models.ForeignKey(
        'dmont.Work',
        on_delete=models.SET_NULL,
        null=True
    )
    reference_type = models.CharField(
        max_length=2,
        choices=ReferenceType,
        default=ReferenceType.INSPIRED
    )

    class Meta:
        abstract = True


class BaseReferencePerson(models.Model):
    reference_person = models.ForeignKey(
        'dmad.Person',
        on_delete=models.SET_NULL,
        null=True
    )

    class Meta:
        abstract = True


class BaseReferenceCorporation(models.Model):
    reference_corporation = models.ForeignKey(
        'dmad.Corporation',
        on_delete=models.SET_NULL,
        null=True
    )

    class Meta:
        abstract = True


class BaseReferencePlace(models.Model):
    reference_place = models.ForeignKey(
        'dmad.Place',
        on_delete=models.SET_NULL,
        null=True
    )

    class Meta:
        abstract = True


class BaseReferenceSubjectTerm(models.Model):
    reference_subject_term = models.ForeignKey(
        'dmad.SubjectTerm',
        on_delete=models.SET_NULL,
        null=True
    )

    class Meta:
        abstract = True
