from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q
from django.urls import reverse
from django.utils.translation import gettext_lazy as _


class Note(models.TextChoices):
    A = 'A', _('A')
    B = 'B', _('B')
    C = 'C', _('C')
    D = 'D', _('D')
    E = 'E', _('E')
    F = 'F', _('F')
    G = 'G', _('G')


class Genre(models.Model):
    genre_name = models.CharField(
        max_length=200,
        null=True,
        blank=True,
        verbose_name=_('genre name')
    )
    definition = models.TextField(
        null=True,
        blank=True,
        verbose_name=_('definition')
    )
    dmad_genre = models.ForeignKey(
        'dmad.SubjectTerm',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        verbose_name=_('DMAD genre')
    )

    class Meta:
        ordering = ['genre_name']
        verbose_name = _('genre')
        verbose_name_plural = _('genres')

    def __str__(self):
        return self.genre_name or str(_('without name'))

    def get_absolute_url(self):
        return reverse('dmont:genre_update', kwargs={'pk': self.pk})

    def get_designator(self):
        return str(self)

    def get_search_placeholder():
        return _('search genres')

    def get_index_title(self):
        return ' '.join(filter(None, [
            self.genre_name,
            self.definition,
            self.dmad_genre.get_designator() if self.dmad_genre else ''
        ]))


class Instrument(models.Model):
    name = models.CharField(
        max_length=200,
        null=True,
        blank=True,
        verbose_name=_('name')
    )
    definition = models.TextField(
        null=True,
        blank=True,
        verbose_name=_('definition')
    )
    abbreviation = models.CharField(
        max_length=20,
        unique=True,
        null=True,
        blank=True,
        verbose_name=_('abbreviation')
    )
    dmad_instrument = models.ForeignKey(
        'dmad.SubjectTerm',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        verbose_name=_('DMAD instrument')
    )

    class Meta:
        ordering = ['name']
        verbose_name = _('instrument')
        verbose_name_plural = _('instruments')

    def __str__(self):
        if self.name and self.abbreviation:
            return f'{self.name} ({self.abbreviation})'
        return self.name or self.abbreviation or str(_('without name'))

    def get_absolute_url(self):
        return reverse('dmont:instrument_update', kwargs={'pk': self.pk})

    def get_designator(self):
        return str(self)

    def get_search_placeholder():
        return _('search instruments')

    def get_index_title(self):
        return ' '.join(filter(None, [
            self.name,
            self.abbreviation,
            self.definition,
            self.dmad_instrument.get_designator() if self.dmad_instrument else ''
        ]))


class Work(models.Model):
    class Category(models.TextChoices):
        MUSIC = 'music', _('music')
        LITERATURE = 'literature', _('literature')
        VISUAL_ARTS = 'visual_arts', _('visual arts')

    name = models.CharField(
        max_length=200,
        null=True,
        blank=True,
        verbose_name=_('name')
    )
    definition = models.TextField(
        null=True,
        blank=True,
        verbose_name=_('definition')
    )
    category = models.CharField(
        max_length=20,
        choices=Category,
        null=True,
        blank=True,
        verbose_name=_('category')
    )
    dmad_work = models.ForeignKey(
        'dmad.Work',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='dmont_works',
        verbose_name=_('DMAD work')
    )

    class Meta:
        ordering = ['name']
        verbose_name = _('work')
        verbose_name_plural = _('works')

    def __str__(self):
        return self.name or str(_('without name'))

    def get_absolute_url(self):
        return reverse('dmont:work_update', kwargs={'pk': self.pk})

    def get_designator(self):
        return str(self)

    def get_search_placeholder():
        return _('search works')

    def get_index_title(self):
        return ' '.join(filter(None, [
            self.name,
            self.definition,
            self.get_category_display() if self.category else '',
            str(self.dmad_work) if self.dmad_work else ''
        ]))


class MediumOfPerformance(models.Model):
    name = models.CharField(
        max_length=200,
        null=True,
        blank=True,
        verbose_name=_('name')
    )
    instruments = models.ManyToManyField(
        'Instrument',
        through='MediumOfPerformanceInstrument',
        related_name='medium_of_performances',
        blank=True,
        verbose_name=_('instruments')
    )

    class Meta:
        ordering = ['name']
        verbose_name = _('medium of performance')
        verbose_name_plural = _('media of performance')

    def __str__(self):
        return self.name or str(_('without name'))

    def get_absolute_url(self):
        return reverse('dmont:medium_of_performance_update', kwargs={'pk': self.pk})

    def get_designator(self):
        return str(self)

    def get_search_placeholder():
        return _('search media of performance')

    def get_index_title(self):
        instrument_names = [
            str(assignment.instrument)
            for assignment in self.instrument_assignments.select_related('instrument')
        ]
        return ' '.join(filter(None, [self.name, *instrument_names]))


class MediumOfPerformanceInstrument(models.Model):
    medium_of_performance = models.ForeignKey(
        'MediumOfPerformance',
        on_delete=models.CASCADE,
        related_name='instrument_assignments',
        verbose_name=_('medium of performance')
    )
    instrument = models.ForeignKey(
        'Instrument',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='medium_of_performance_assignments',
        verbose_name=_('instrument')
    )
    quantity = models.PositiveIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1)],
        verbose_name=_('quantity')
    )
    tuning = models.CharField(
        max_length=1,
        choices=Note.choices,
        null=True,
        blank=True,
        verbose_name=_('tuning')
    )

    class Meta:
        ordering = ['medium_of_performance', 'instrument']
        verbose_name = _('medium of performance instrument')
        verbose_name_plural = _('medium of performance instruments')
        constraints = [
            models.CheckConstraint(
                condition=Q(quantity__gt=0) | Q(quantity__isnull=True),
                name='medium_of_performance_instrument_quantity_positive'
            )
        ]

    def __str__(self):
        return f'{self.instrument} ({self.quantity})'

    def get_absolute_url(self):
        return reverse(
            'dmont:medium_of_performance_instrument_update',
            kwargs={'pk': self.pk}
        )

    def get_designator(self):
        return str(self)

    def get_search_placeholder():
        return _('search medium of performance instruments')

    def get_index_title(self):
        return ' '.join(filter(None, [
            str(self.medium_of_performance),
            str(self.instrument),
            str(self.quantity),
            self.tuning
        ]))
