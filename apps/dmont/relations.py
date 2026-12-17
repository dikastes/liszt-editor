"""Querysets for reverse relations from dmad and dmont entities into dmont."""

from .models import Genre, Instrument, MediumOfPerformance, Work


def subject_term_genres(obj):
    return Genre.objects.filter(dmad_genre=obj)


def subject_term_instruments(obj):
    return Instrument.objects.filter(dmad_instrument=obj)


def instrument_medium_of_performances(obj):
    return MediumOfPerformance.objects.filter(instruments=obj).distinct()


def dmad_work_works(obj):
    return Work.objects.filter(dmad_work=obj)
