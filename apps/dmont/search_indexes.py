from haystack import indexes

from .models import (
    Genre,
    Instrument,
    MediumOfPerformance,
    MediumOfPerformanceInstrument,
)


class GenreIndex(indexes.SearchIndex, indexes.Indexable):
    text = indexes.NgramField(document=True, use_template=True)

    def get_model(self):
        return Genre

    def index_queryset(self, using=None):
        return self.get_model().objects.all()


class InstrumentIndex(indexes.SearchIndex, indexes.Indexable):
    text = indexes.NgramField(document=True, use_template=True)

    def get_model(self):
        return Instrument

    def index_queryset(self, using=None):
        return self.get_model().objects.all()


class MediumOfPerformanceIndex(indexes.SearchIndex, indexes.Indexable):
    text = indexes.NgramField(document=True, use_template=True)

    def get_model(self):
        return MediumOfPerformance

    def index_queryset(self, using=None):
        return self.get_model().objects.all()


class MediumOfPerformanceInstrumentIndex(indexes.SearchIndex, indexes.Indexable):
    text = indexes.NgramField(document=True, use_template=True)

    def get_model(self):
        return MediumOfPerformanceInstrument

    def index_queryset(self, using=None):
        return self.get_model().objects.all()
