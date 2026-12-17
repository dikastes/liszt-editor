from django.shortcuts import get_object_or_404
from django.utils.translation import gettext_lazy as _
from django.views.generic import ListView

from dmad_on_django.models import SubjectTerm, Work as DmadWork
from dmad_on_django.registry import get_links

from .. import relations
from ..models import Genre, Instrument, MediumOfPerformance, Work


class DmontReverseRelationView(ListView):
    template_name = 'dmont/related_list.html'
    paginate_by = 10
    source_model = None
    page_title = ''

    def get_source_object(self):
        return get_object_or_404(self.source_model, pk=self.kwargs['pk'])

    def get_relation_queryset(self, obj):
        raise NotImplementedError('Subclasses must implement get_relation_queryset().')

    def get_queryset(self):
        self.source_object = self.get_source_object()
        return self.get_relation_queryset(self.source_object).distinct()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['object'] = self.source_object
        context['page_title'] = self.page_title
        context['reverse_links'] = get_links(self.source_object)
        return context


class SubjectTermGenresView(DmontReverseRelationView):
    model = Genre
    source_model = SubjectTerm
    page_title = _('genres')

    def get_relation_queryset(self, obj):
        return relations.subject_term_genres(obj)


class SubjectTermInstrumentsView(DmontReverseRelationView):
    model = Instrument
    source_model = SubjectTerm
    page_title = _('instruments')

    def get_relation_queryset(self, obj):
        return relations.subject_term_instruments(obj)


class InstrumentMediumOfPerformancesView(DmontReverseRelationView):
    model = MediumOfPerformance
    source_model = Instrument
    page_title = _('media of performance')

    def get_relation_queryset(self, obj):
        return relations.instrument_medium_of_performances(obj)


class DmadWorkWorksView(DmontReverseRelationView):
    model = Work
    source_model = DmadWork
    page_title = _('works')

    def get_relation_queryset(self, obj):
        return relations.dmad_work_works(obj)
