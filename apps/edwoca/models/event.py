from django.db import models
from django.utils.translation import gettext_lazy as _
from dmrism.models.base import BaseContributor


class Event(models.Model):
    class Type(models.TextChoices):
        PUBLISHED = 'PUB', _('Published')

    class Label(models.TextChoices):
        MENTION = 'MN', _('mention')
        OCCUPATION = 'OC', _('occupation')

    period = models.ForeignKey(
            'dmad.Period',
            on_delete=models.SET_NULL,
            null = True,
            blank = True,
            related_name = 'events',
            verbose_name = _('period')
        )
    event_type = models.CharField(
            max_length=10,
            choices=Type,
            default=Type.PUBLISHED,
            verbose_name = _('event type')
        )
    label = models.CharField(
            max_length=10,
            choices=Label,
            default=Label.MENTION,
            verbose_name = _('label')
        )
    contributors = models.ManyToManyField(
            'dmad.Person',
            through = 'EventContributor',
            related_name = 'events',
            verbose_name = _('participants')
        )
    corporation_contributors = models.ManyToManyField(
            'dmad.Corporation',
            through = 'EventContributor',
            related_name = 'contributing_events',
            verbose_name = _('participants')
        )
    places = models.ManyToManyField(
            'dmad.Place',
            blank = True,
            related_name = 'events',
            verbose_name = _('places')
        )

    def __str__(self):
        parts = []
        if self.period and self.period.display:
            parts.append(str(self.period.display))
        place_names = ', '.join(str(place) for place in self.places.all())
        if place_names:
            parts.append(place_names)
        if parts:
            return ' – '.join(parts)
        return _('event')


class EventContributor(models.Model):
    Role = BaseContributor.Role

    event = models.ForeignKey(
        'Event',
        on_delete=models.CASCADE,
        related_name='contributor_relations'
    )
    person = models.ForeignKey(
        'dmad.Person',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='event_contributor_relations'
    )
    corporation = models.ForeignKey(
        'dmad.Corporation',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='event_contributor_relations'
    )
    role = models.CharField(
            max_length=10,
            choices=BaseContributor.Role,
            default=BaseContributor.Role.COMPOSER,
            verbose_name = _('role')
        )

    @property
    def contributor(self):
        return self.person or self.corporation

    def __str__(self):
        return f'{self.contributor} ({self.get_role_display()})'
