from django.forms import inlineformset_factory
from django.core.exceptions import ImproperlyConfigured
from django.http import Http404, FileResponse
from django.shortcuts import redirect, get_object_or_404, render
from django.urls import reverse, reverse_lazy
from django.utils.translation import gettext_lazy as _
from django.views.generic import ListView, DetailView
from django.views.generic.edit import UpdateView, FormView, CreateView, DeleteView
from django.db.models import Case, When
from liszt_util.forms import FramedSearchForm, SearchForm
from dmad_on_django.models import Person, Status, Corporation, Place, Period
from bib.models import ZotItem
from ..forms import LetterForm, LetterMentioningForm
from liszt_util.tools import snake_to_camel_case, camel_to_snake_case
from haystack.generic_views import SearchView
from ..models import Work, Expression, Manifestation, Item, Letter, LetterMentioning, Tag, Event, EventContributor
from dmrism.models import Library
from edwoca import forms as edwoca_forms
from edwoca import models as edwoca_models
from django.apps import apps
from pathlib import Path
from urllib.parse import urlencode
from django.conf import settings


def dump(request):
    db_path = Path(settings.BASE_DIR) / 'data' / 'db.sqlite3'

    if not db_path.exists():
        raise Http404('database file not found')

    return FileResponse(
            open(db_path, 'rb'),
            as_attachment = True,
            filename = 'db.sqlite3'
        )


def index(request):
    return redirect('edwoca:work_search')


def htmx_search(request):
    app = request.GET.get('app', 'dmrism')
    target_app = request.GET.get('target_app', 'dmad')
    target_model_name = request.GET.get('target_model')
    model_id = request.GET.get('model_id')
    model_name = request.GET.get('model_name')

    manifestation_id = request.GET.get('manifestation_id')
    search_type = request.GET.get('search_type')
    field_name = request.GET.get('field_name')
    multiplicity = request.GET.get('multiplicity')
    label = request.GET.get('label')
    search_key = request.GET.get('search_key')
    is_singleton = request.GET.get('is_singleton')

    search_form = SearchForm(request.GET)

    if search_form.is_valid():

        try:
            model = apps.get_model(target_app, target_model_name)
        except LookupError:
            raise Http404

        results = search_form.search().models(model)

        if is_singleton in ('true', 'True', '1'):
            results = results.filter(is_singleton=True)
        elif is_singleton in ('false', 'False', '0'):
            results = results.filter(is_singleton=False)

        results = results[:10]

        return render(request, 'edwoca/partials/htmx/display_results.html', {
            'results': results,
            'app': app,
            'target_app': target_app,
            'model_name': model_name,
            'target_model_name': target_model_name,
            'model_id': model_id,
            'target_id': manifestation_id,
            'search_type': search_type,
            'field_name': field_name,
            'multiplicity': multiplicity,
            'label': label,
            'search_key': search_key,
            'is_singleton': is_singleton,
            'no_result_msg': _('no search results') if not results else None
        })

    raise Http404


def htmx_update(request):
    app = request.POST.get('app')
    model_name = request.POST.get('model_name')
    target_app = request.POST.get('target_app', 'dmad')
    target_model_name = request.POST.get('target_model')
    model_id = request.POST.get('model_id')
    target_model_id = request.POST.get('target_model_id')
    field_name = request.POST.get('field_name')
    label_htmx = request.POST.get('label', 'Selected')
    multiplicity = request.POST.get('multiplicity', 'single') or 'single'

    try:
        target_model = apps.get_model(target_app, target_model_name)
        model = apps.get_model(app, model_name)

        if not model or not target_model:
            raise Http404("Model does not exist")

    except Exception as e:
        raise Http404(f"Defect model configuration: {e}")

    entity = get_object_or_404(model, pk=model_id)
    target = get_object_or_404(target_model, pk=target_model_id)

    if multiplicity == 'single':
        setattr(entity, field_name, target)
        entity.save()
    else:
        qs = getattr(entity, field_name)
        qs.add(target)

    return render(request, 'edwoca/partials/htmx/selected.html', {
        'target': target,
        'label': label_htmx,
        'multiplicity': multiplicity
    })


class EdwocaListView(ListView):
    template_name = 'edwoca/list.html'
    paginate_by = 10

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form'] = FramedSearchForm()
        context['work_count'] = Work.objects.count()
        context['expression_count'] = Expression.objects.count()
        context['manifestation_count'] = Manifestation.objects.filter(is_singleton = False).count()
        context['singleton_count'] = Manifestation.objects.filter(is_singleton = True).count()
        context['item_count'] = Item.objects.filter(manifestation__is_singleton = False).count()
        context['library_count'] = Library.objects.count()
        context['letter_count'] = Letter.objects.count()
        context['tag_count'] = Tag.objects.count()
        context['list_entity_type'] = self.model.__name__.lower()

        return context


class EntityMixin:
    def get_model_name(self):
        if not self.model:
            raise ImproperlyConfigured(f"{self.__class__.__name__} requires a 'model' attribute.")
        return camel_to_snake_case(self.model.__name__)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['entity_type'] = self.get_model_name()
        return context


class EdwocaSearchView(SearchView):
    template_name = 'edwoca/list.html'
    form_class = FramedSearchForm
    paginate_by = 10

    def get_model_name(self):
        return self.model.__name__

    def get(self, request, *args, **kwargs):
        query = request.GET.get('q', '')

        # redirect to list view if empty query
        if not query or query == '':
            return redirect(f'edwoca:{camel_to_snake_case(self.get_model_name())}_list')

        return super().get(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        context['work_count'] = Work.objects.count()
        context['expression_count'] = Expression.objects.count()
        context['manifestation_count'] = Manifestation.objects.filter(is_singleton = False).count()
        context['singleton_count'] = Manifestation.objects.filter(is_singleton = True).count()
        context['item_count'] = Item.objects.filter(manifestation__is_singleton = False).count()
        context['library_count'] = Library.objects.count()
        context['letter_count'] = Letter.objects.count()
        context['object_list'] = [ result.object for result in context['object_list'] if result ]

        total_results = context['paginator'].count
        current_page = int(self.request.GET.get('page', 1))
        first_result_on_page = (current_page - 1) * 10 + 1 if total_results > 0 else 0
        last_result_on_page = first_result_on_page + 9 if first_result_on_page + 9 <= total_results else total_results

        context['total_results'] = total_results
        context['first_result_on_page'] = first_result_on_page
        context['last_result_on_page'] = last_result_on_page
        context['list_entity_type'] = self.get_model_name().lower()
        context['query'] = self.request.GET.get('q', '')

        return context

    def get_queryset(self):
        qs = super().get_queryset()

        return qs.models(getattr(edwoca_models, self.get_model_name()))


class SimpleFormView(EntityMixin, UpdateView):
    template_name = 'edwoca/simple_form.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if hasattr(self, 'view_title'):
            context['view_title'] = self.view_title
        context['property'] = self.property
        return context

    def get_form_class(self):
        class_name = f"{snake_to_camel_case(self.get_model_name())}{snake_to_camel_case(self.get_property())}Form"
        return getattr(edwoca_forms, class_name)

    def get_success_url(self):
        return reverse_lazy(f"edwoca:{camel_to_snake_case(self.get_model_name())}_{self.get_property()}", kwargs={'pk': self.object.pk})

    def get_property(self):
        if not self.property:
            raise ImproperlyConfigured(f"{self.__class__.__name__} requires a 'property' attribute.")

        return self.property


class EventHistoryUpdateView(EntityMixin, UpdateView):
    template_name = 'edwoca/event_history.html'
    history_url_name = None
    add_event_string = 'add-event'
    remove_event_string = 'remove-event'
    remove_contributor_string = 'remove-contributor'
    remove_place_string = 'remove-place'
    open_collapse_field = 'open_collapse'

    def get_open_collapse_ids(self):
        if self.request.method == 'POST':
            values = self.request.POST.getlist(self.open_collapse_field)
        else:
            values = self.request.GET.getlist(self.open_collapse_field)
        return [value for value in values if value]

    def get_success_url(self, open_collapse_ids=None):
        url = reverse(self.history_url_name, kwargs={'pk': self.object.pk})
        if open_collapse_ids:
            query_string = urlencode(
                {self.open_collapse_field: open_collapse_ids},
                doseq=True,
            )
            return f'{url}?{query_string}'
        return url

    def redirect_to_success(self, open_collapse_ids=None):
        if open_collapse_ids is None:
            open_collapse_ids = self.get_open_collapse_ids()
        return redirect(self.get_success_url(open_collapse_ids))

    def parse_pair(self, value):
        try:
            first, second = value.split(':', 1)
            return int(first), int(second)
        except (AttributeError, ValueError):
            raise Http404

    def get_event(self, event_id):
        event = get_object_or_404(Event, pk=event_id)
        if not self.object.events.filter(pk=event.pk).exists():
            raise Http404
        return event

    def get_event_entries(self, data=None):
        entries = []
        for event in self.object.events.order_by('pk'):
            prefix = f'event-{event.pk}'
            if data is not None:
                event_form = edwoca_forms.EventForm(data, instance=event, prefix=prefix)
            else:
                event_form = edwoca_forms.EventForm(instance=event, prefix=prefix)
            contributor_forms = []
            for relation in event.contributor_relations.select_related('person', 'corporation').order_by('pk'):
                contributor_prefix = f'event-contributor-{relation.pk}'
                if data is not None:
                    contributor_form = edwoca_forms.EventContributorForm(data, instance=relation, prefix=contributor_prefix)
                else:
                    contributor_form = edwoca_forms.EventContributorForm(instance=relation, prefix=contributor_prefix)
                contributor_forms.append(contributor_form)
            entries.append({
                'event': event,
                'form': event_form,
                'contributor_forms': contributor_forms,
                'places': event.places.all()
            })
        return entries

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()

        if self.add_event_string in request.POST:
            event = Event.objects.create(period=Period.objects.create())
            self.object.events.add(event)
            open_collapse_ids = self.get_open_collapse_ids()
            open_collapse_ids.append(str(event.pk))
            return self.redirect_to_success(open_collapse_ids)

        if self.remove_event_string in request.POST:
            event = self.get_event(request.POST.get(self.remove_event_string))
            removed_id = str(event.pk)
            self.object.events.remove(event)
            if not event.works.exists() and not event.expressions.exists():
                event.delete()
            open_collapse_ids = [
                collapse_id
                for collapse_id in self.get_open_collapse_ids()
                if collapse_id != removed_id
            ]
            return self.redirect_to_success(open_collapse_ids)

        if self.remove_contributor_string in request.POST:
            relation = get_object_or_404(EventContributor, pk=request.POST.get(self.remove_contributor_string))
            if not self.object.events.filter(pk=relation.event_id).exists():
                raise Http404
            relation.delete()
            return self.redirect_to_success()

        if self.remove_place_string in request.POST:
            event_id, place_id = self.parse_pair(request.POST.get(self.remove_place_string))
            event = self.get_event(event_id)
            place = get_object_or_404(Place, pk=place_id)
            event.places.remove(place)
            return self.redirect_to_success()

        form = self.get_form()
        event_entries = self.get_event_entries(data=request.POST)

        all_forms = [form]
        all_forms += [entry['form'] for entry in event_entries]
        all_forms += [
            contributor_form
            for entry in event_entries
            for contributor_form in entry['contributor_forms']
        ]

        if all(f.is_valid() for f in all_forms):
            form.save()
            for entry in event_entries:
                event_form = entry['form']
                event_form.save()
                for contributor_form in entry['contributor_forms']:
                    contributor_form.save()

                period = entry['event'].period
                prefix = event_form.prefix
                if period and f'{prefix}-calculate-machine-readable-date' in request.POST:
                    period.parse_display()
                    period.save()
                elif period and f'{prefix}-clear-machine-readable-date' in request.POST:
                    period.not_before = None
                    period.not_after = None
                    period.assumed = False
                    period.inferred = False
                    period.save()
            return self.redirect_to_success()

        return self.render_to_response(self.get_context_data(
            form=form,
            event_entries=event_entries
        ))

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        if 'form' not in kwargs:
            context['form'] = self.get_form()
        if 'event_entries' not in kwargs:
            context['event_entries'] = self.get_event_entries()

        context['add_event_string'] = self.add_event_string
        context['remove_event_string'] = self.remove_event_string
        context['remove_contributor_string'] = self.remove_contributor_string
        context['remove_place_string'] = self.remove_place_string
        context['open_collapse_ids'] = self.get_open_collapse_ids()

        return context


class FormsetUpdateView(UpdateView):
    template_name = 'edwoca/simple_formset.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if 'form' not in kwargs:
            context['form'] = self.form_class(instance = self.object)
        else:
            context['form'] = kwargs['form']
        return context

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()

        if 'add-form' in request.POST:
            data = request.POST.copy()
            total_forms = int(data.get(f'{self.formset_property}-TOTAL_FORMS', 0))
            data[f'{self.formset_property}-TOTAL_FORMS'] = str(total_forms + 1)
            # Language default is now handled by the formset factory's initial parameter
            form = self.form_class(data, instance=self.object)
            return self.render_to_response(self.get_context_data(form=form))

        form = self.form_class(request.POST, instance=self.object)

        if form.is_valid():
            form.save()
            return redirect(self.get_success_url())

        return self.render_to_response(self.get_context_data(form=form))


class TitleUpdateView(FormsetUpdateView):

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if 'form' not in kwargs and hasattr(self, 'object') and self.object:
            manager = getattr(self.object, self.formset_property)
            queryset = manager.order_by(
                Case(
                    When(status=Status.PRIMARY, then=0),
                    When(status=Status.ALTERNATIVE, then=1),
                    When(status=Status.TEMPORARY, then=2),
                    default=3
                )
            )
            context['form'] = self.form_class(instance=self.object, queryset=queryset)
        return context


class RelationsUpdateView(UpdateView):

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        search_form = FramedSearchForm(self.request.GET or None)
        context['searchform'] = search_form
        context['show_search_form'] = True

        if search_form.is_valid() and search_form.cleaned_data.get('q'):
            context['query'] = search_form.cleaned_data.get('q')
            target_model = getattr(edwoca_models, snake_to_camel_case(self.request.GET['target_model']))
            filter = self.request.GET['filter-field'] or None
            filter_value = self.request.GET['filter-value'] or None
            if filter:
                context[f"found_{camel_to_snake_case(target_model.__name__)}s"] = search_form.search().models(target_model).filter(**{filter: filter_value})
            else:
                context[f"found_{camel_to_snake_case(target_model.__name__)}s"] = search_form.search().models(target_model)

            context['target_model'] = target_model
            context['filter_field'] = filter
            context['filter_value'] = filter_value

        return context


class RelatedEntityAddView(FormView):

    def get_form_name(self):
        return f"{self.model.__name__}Form"

    def get_model_name(self):
        return self.get_related_model_name().replace('related_', '')

    def get_related_model_name(self):
        return camel_to_snake_case(self.model.__name__)

    def get_form_class(self):
        return getattr(edwoca_forms, self.get_form_name())

    def get_success_url(self):
        return reverse_lazy(f"edwoca:{self.get_model_name()}_relations", kwargs={'pk': self.kwargs['pk']})

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()

        kwargs['initial'] = {
            f"source_{self.get_model_name()}": self.kwargs['pk'],
            f"target_{self.get_model_name()}": self.kwargs[f"target_{self.get_related_model_name()}"],
        }
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        model = getattr(edwoca_models, snake_to_camel_case(self.get_model_name()))
        context['show_search_form'] = False
        context[f"target_{self.get_related_model_name()}"] = model.objects.get(pk=self.kwargs[f"target_{self.get_related_model_name()}"])
        context['entity_type'] = self.get_model_name()
        context['object'] = model.objects.get(pk=self.kwargs["pk"])
        return context

    def form_valid(self, form):
        form.save()
        return super().form_valid(form)


class ContributorsUpdateView(UpdateView):
    template_name = 'edwoca/contributor_update.html'
    include_corporations = False

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        search_form = SearchForm(self.request.GET or None)
        context['searchform'] = search_form
        context['show_search_form'] = True

        if search_form.is_valid() and search_form.cleaned_data.get('q'):
            context['query'] = search_form.cleaned_data.get('q')
            results = search_form.search()
            context["found_contributors"] = results.models(Person)
            if self.include_corporations:
                context["found_corporations"] = results.models(Corporation)

        return context


class ContributorAddView(EntityMixin, FormView):
    template_name = 'edwoca/contributor_update.html'
    contributor_type = 'person'

    def get_form_name(self):
        return f"{self.model.__name__}Form"

    def get_form_class(self):
        return getattr(edwoca_forms, self.get_form_name())

    def get_success_url(self):
        return reverse_lazy(f"edwoca:{self.get_model_name()}_contributors", kwargs={'pk': self.kwargs['pk']})

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()

        kwargs['initial'] = {
            f"{self.get_model_name()}": self.kwargs['pk'],
            self.contributor_type: self.kwargs[self.contributor_type],
        }
        return kwargs

    def get_model_name(self):
        return camel_to_snake_case(super().get_model_name()).replace('_contributor', '')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        model = getattr(edwoca_models, snake_to_camel_case(self.get_model_name()))
        context['show_search_form'] = False
        contributor_model = Person if self.contributor_type == 'person' else Corporation
        contributor = contributor_model.objects.get(pk=self.kwargs[self.contributor_type])
        context[self.contributor_type] = contributor
        context['contributor'] = contributor
        context['object'] = model.objects.get(pk=self.kwargs["pk"])
        context['entity_type'] = self.get_model_name()
        return context

    def form_valid(self, form):
        form.save()
        return super().form_valid(form)


class BaseBibliographyUpdateView(EntityMixin, UpdateView):
    fields = []
    property = 'bib'
    template_name = 'edwoca/bib_update.html'

    def form_valid(self, form):
        context = self.get_context_data()
        bib_forms = context['bib_forms']

        if not all(f.is_valid() for f in bib_forms):
            return self.form_invalid(form)

        self.object = form.save()

        for f in bib_forms:
            f.save()

        return redirect(self.get_success_url())

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        bib_forms = []
        for bib in self.object.bib_set.all():
            bib_form = self.form(
                    prefix = f'bib_{bib.pk}',
                    instance = bib,
                    data = self.request.POST or None
                )
            bib_forms.append(bib_form)
        context['bib_forms'] = bib_forms

        zotitem_search_form = SearchForm(self.request.GET or None, prefix='zotitem')
        context['zotitem_searchform'] = zotitem_search_form
        context['show_zotitem_search_form'] = True

        if zotitem_search_form.is_valid() and zotitem_search_form.cleaned_data.get('q'):
            context['zotitem_query'] = zotitem_search_form.cleaned_data.get('q')
            context['found_bibs'] = zotitem_search_form.search().models(ZotItem)

        letter_search_form = SearchForm(self.request.GET or None, prefix='letter')
        context['letter_searchform'] = letter_search_form
        context['show_letter_search_form'] = True

        if letter_search_form.is_valid() and letter_search_form.cleaned_data.get('q'):
            context['letter_query'] = letter_search_form.cleaned_data.get('q')
            context["found_letters"] = letter_search_form.search().models(Letter)

        return context


class BaseHistoryUpdateView(SimpleFormView):
    property = 'history'
    template_name = 'edwoca/history.html'

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()

        if 'remove-place' in request.POST:
            place_id = request.POST.get('remove-place')
            place = get_object_or_404(getattr(self.object, self.place_set_property).all(), pk=place_id)
            place.delete()
            return redirect(self.view_name, pk=self.object.id)

        form = self.get_form()

        if not form.is_valid():
            return self.form_invalid(form)

        place_forms = []
        for place in getattr(self.object, self.place_set_property).all():
            place_form = self.place_form(request.POST, instance = place, prefix=f'place-{place.id}')
            if not place_form.is_valid():
                return self.form_invalid(form)
            place_forms.append(place_form)

        for place_form in place_forms:
            place_form.save()

        self.object = form.save()
        period = self.object.period

        if 'calculate-machine-readable-date' in request.POST:
            period.parse_display()
            period.save()
        elif 'clear-machine-readable-date' in request.POST:
            period.not_before = None
            period.not_after = None
            period.assumed = False
            period.inferred = False
            period.save()

        return redirect(self.view_name, pk = self.object.id)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        search_form = SearchForm(self.request.GET or None)
        context['searchform'] = search_form
        context['show_search_form'] = True

        context['place_forms'] = []
        for place in getattr(self.object, self.place_set_property).all():
            place_form = self.place_form(instance = place, prefix=f'place-{place.id}')
            context['place_forms'].append(place_form)

        if search_form.is_valid() and search_form.cleaned_data.get('q'):
            context['query'] = search_form.cleaned_data.get('q')
            context["found_places"] = search_form.search().models(Place)

        return context

    def get_model(self):
        return self.model.__name__
