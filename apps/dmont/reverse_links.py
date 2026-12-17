"""Registration of reverse links from dmad and dmont entities into dmont."""

from django.urls import reverse
from django.utils.translation import gettext_lazy as _

from dmad_on_django.models import SubjectTerm, Work as DmadWork
from dmad_on_django.registry import ReverseLink, register

from . import relations
from .models import Instrument


def _make_provider(url_name, label, queryset_func, order):
    def provider(obj):
        return ReverseLink(
            label=label,
            url=reverse(f'dmont:{url_name}', kwargs={'pk': obj.pk}),
            count=queryset_func(obj).count(),
            order=order,
        )

    return provider


RELATIONS = [
    (SubjectTerm, 'genres', 'subject_term_genres', _('genres'),
     relations.subject_term_genres, 30),
    (SubjectTerm, 'instruments', 'subject_term_instruments', _('instruments'),
     relations.subject_term_instruments, 40),
    (Instrument, 'medium_of_performances', 'instrument_medium_of_performances',
     _('media of performance'), relations.instrument_medium_of_performances, 10),
    (DmadWork, 'works', 'dmad_work_works', _('works'),
     relations.dmad_work_works, 30),
]


def register_all():
    for model, key, url_name, label, queryset_func, order in RELATIONS:
        register(
            model,
            key,
            _make_provider(url_name, label, queryset_func, order),
            order=order,
        )
