from django.db.models import Q
from django.shortcuts import redirect, render
from django.urls import reverse, reverse_lazy
from django.views.generic import CreateView, DeleteView, ListView, UpdateView
from haystack.generic_views import SearchView
from liszt_util.forms import FramedSearchForm
from liszt_util.graphing import graphviz_available
from liszt_util.tools import camel_to_snake_case

from dmad_on_django.models import SubjectTerm, Work as DmadWork
from dmad_on_django.registry import get_links

from ..models import (
    Genre,
    Instrument,
    MediumOfPerformance,
    MediumOfPerformanceInstrument,
    Work,
)
from .graph import TREE_ENTITIES


def index(request):
    return redirect('dmont:genre_list')


def subject_term_search(request):
    query = request.GET.get('q', '').strip()
    field_name = request.GET.get('field_name', 'dmad_genre')

    results = SubjectTerm.objects.none()
    if query:
        results = SubjectTerm.objects.filter(
            Q(names__name__icontains=query)
            | Q(gnd_id__icontains=query)
            | Q(interim_designator__icontains=query)
        ).distinct()[:10]

    return render(request, 'dmont/partials/subject_term_search_results.html', {
        'results': results,
        'field_name': field_name,
        'query': query,
    })


def dmad_work_search(request):
    query = request.GET.get('q', '').strip()
    field_name = request.GET.get('field_name', 'dmad_work')

    results = DmadWork.objects.none()
    if query:
        results = DmadWork.objects.filter(
            Q(names__name__icontains=query)
            | Q(gnd_id__icontains=query)
            | Q(interim_designator__icontains=query)
        ).distinct()[:10]

    return render(request, 'dmont/partials/dmad_work_search_results.html', {
        'results': results,
        'field_name': field_name,
        'query': query,
    })


class DmontContextMixin:
    def get_entity_type(self):
        return camel_to_snake_case(self.model.__name__)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        entity_type = self.get_entity_type()
        context.update({
            'active': entity_type,
            'entity_type': entity_type,
            'genre_count': Genre.objects.count(),
            'instrument_count': Instrument.objects.count(),
            'medium_of_performance_count': MediumOfPerformance.objects.count(),
            'medium_of_performance_instrument_count':
                MediumOfPerformanceInstrument.objects.count(),
            'work_count': Work.objects.count(),
            'graphviz_available': graphviz_available(),
            'is_tree_view': False,
            'tree_toggle_url': (
                reverse(f'dmont:{entity_type}_tree')
                if entity_type in TREE_ENTITIES
                else None
            ),
        })
        return context


class DmontViewMixin(DmontContextMixin):
    def get_success_url(self):
        return reverse_lazy(
            f'dmont:{self.get_entity_type()}_update',
            kwargs={'pk': self.object.pk}
        )


class ReverseLinksMixin:
    """Expose the registered reverse links of the current dmont object."""

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        obj = getattr(self, 'object', None)
        context['reverse_links'] = get_links(obj) if obj is not None else []
        return context


class DmontListView(DmontContextMixin, ListView):
    template_name = 'dmont/list.html'
    paginate_by = 10

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form'] = FramedSearchForm(
            placeholder=self.model.get_search_placeholder()
        )
        context['search_url'] = f'dmont:{self.get_entity_type()}_search'
        return context

    def get(self, request, *args, **kwargs):
        response = super().get(request, *args, **kwargs)

        if request.htmx:
            context = self.get_context_data()
            return render(request, 'dmont/partials/list_htmx.html', context)
        return response


class DmontSearchView(DmontContextMixin, SearchView):
    template_name = 'dmont/list.html'
    form_class = FramedSearchForm
    paginate_by = 10

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['placeholder'] = self.model.get_search_placeholder()
        return kwargs

    def get(self, request, *args, **kwargs):
        query = request.GET.get('q', '')

        if not query:
            return redirect(f'dmont:{self.get_entity_type()}_list')

        return super().get(request, *args, **kwargs)

    def form_valid(self, form):
        self.sqs = form.search().models(self.model)
        context = self.get_context_data(**{
            self.form_name: form,
            'query': form.cleaned_data.get(self.search_field),
            'object_list': self.sqs,
        })

        if self.request.htmx:
            return render(self.request, 'dmont/partials/list_htmx.html', context)

        return self.render_to_response(context)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['object_list'] = [result.object for result in context['object_list']]
        context['search_url'] = f'dmont:{self.get_entity_type()}_search'
        return context

    def get_model(self):
        return self.model


class DmontCreateView(DmontViewMixin, CreateView):
    template_name = 'dmont/create.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['view'] = 'create'
        return context


class DmontUpdateView(ReverseLinksMixin, DmontViewMixin, UpdateView):
    template_name = 'dmont/form_view.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['object'] = self.object
        context['view'] = 'update'
        return context


class DmontDeleteView(ReverseLinksMixin, DmontViewMixin, DeleteView):
    template_name = 'dmont/delete.html'

    def get_success_url(self):
        return reverse_lazy(f'dmont:{self.get_entity_type()}_list')

    def dispatch(self, request, *args, **kwargs):
        obj = self.get_object()
        if get_links(obj):
            return redirect(obj.get_absolute_url())
        return super().dispatch(request, *args, **kwargs)
