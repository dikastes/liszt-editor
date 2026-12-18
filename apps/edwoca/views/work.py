from .base import *
from .references import (
    WORK_REFERENCE_MODELS,
    handle_references,
)
from ..models.work import *
from ..forms.work import *
from ..forms.expression import ExpressionCreateForm
from ..models import Manifestation
from dmad_on_django.models import Person, Place, Corporation, Status
from dmont.models import Genre
from edwoca.forms import EdwocaSearchForm
from bib.models import ZotItem
from ..models.letter import Letter
from django.db import transaction
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.utils.translation import gettext_lazy as _
from django.views.generic import DeleteView
from django.views.generic.detail import DetailView


class WorkDetailView(EntityMixin, DetailView):
    model = Work


class WorkUpdateView(EntityMixin, UpdateView):
    model = Work
    form = WorkForm


class WorkListView(EdwocaListView):
    model = Work

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = _('works')
        return context


def work_create(request):
    if request.method == 'POST':
        form = WorkCreateForm(request.POST)
        if form.is_valid():
            work = Work.objects.create()
            if form.cleaned_data.get('temporary_title'):
                WorkTitle.objects.create(
                    work=work,
                    title=form.cleaned_data['temporary_title'],
                    status=Status.TEMPORARY
                )
            return redirect('edwoca:work_update', pk=work.pk)
    else:
        form = WorkCreateForm()

    return render(request, 'edwoca/create_work.html', {
        'form': form,
    })


def work_update(request, pk):
    work = get_object_or_404(Work, pk = pk)
    add_tag_string = 'add-tag'
    remove_tag_string = 'remove-tag'
    remove_genre_string = 'remove-genre'
    delete_expression_string = 'delete-expression'
    add_expression_string = 'add-expression'
    foreign_catalog_number_string = 'foreign-catalog-number'
    add_foreign_catalog_number_string = f'add-{foreign_catalog_number_string}'
    remove_foreign_catalog_number_string = f'remove-{foreign_catalog_number_string}'
    template = 'edwoca/work_update.html'

    context = {
        'add_tag_string': add_tag_string,
        'remove_tag_string': remove_tag_string,
        'remove_genre_string': remove_genre_string,
        'delete_expression_string': delete_expression_string,
        'add_expression_string': add_expression_string,
        'add_foreign_catalog_number_string': add_foreign_catalog_number_string,
        'remove_foreign_catalog_number_string': remove_foreign_catalog_number_string,
        'object': work,
        'entity_type': 'work',
        'tags': Tag.objects.all()
    }

    if request.method == 'POST':
        form = WorkForm(request.POST, instance = work)

        foreign_catalog_number_forms = []
        for foreign_catalog_number in work.foreign_catalog_numbers.all():
            prefix = f'{foreign_catalog_number_string}-{foreign_catalog_number.pk}'
            foreign_catalog_number_form = WorkForeignCatalogNumberForm(request.POST, instance = foreign_catalog_number, prefix = prefix)
            foreign_catalog_number_forms += [ foreign_catalog_number_form ]

        all_forms = foreign_catalog_number_forms + [ form ]
        if all(f.is_valid() for f in all_forms):
            add_expression_requested = add_expression_string in request.POST
            with transaction.atomic():
                for form in all_forms:
                    form.save()

                if delete_expression_string in request.POST:
                    expression_pk = request.POST.get(delete_expression_string, '')
                    expression = get_object_or_404(Expression, pk = expression_pk)
                    expression.delete()

                if add_foreign_catalog_number_string in request.POST:
                    WorkForeignCatalogNumber.objects.create(work = work)

                if remove_foreign_catalog_number_string in request.POST:
                    catalog_number_pk = request.POST.get(remove_foreign_catalog_number_string)
                    catalog_number = get_object_or_404(WorkForeignCatalogNumber, pk = catalog_number_pk)
                    catalog_number.delete()

                if add_tag_string in request.POST:
                    tag_pk = request.POST.get(add_tag_string)
                    tag = get_object_or_404(Tag, pk = tag_pk)
                    tag.works.add(work)
                    tag.save()

                if remove_tag_string in request.POST:
                    tag_pk = request.POST.get(remove_tag_string)
                    tag = get_object_or_404(Tag, pk = tag_pk)
                    tag.works.remove(work)
                    tag.save()

                if remove_genre_string in request.POST:
                    genre_pk = request.POST.get(remove_genre_string)
                    genre = get_object_or_404(Genre, pk = genre_pk)
                    work.genres.remove(genre)
            if add_expression_requested:
                return redirect('edwoca:expression_create', pk = pk)
        else:
            context.update({
                'form': form,
                'foreign_catalog_number_forms': foreign_catalog_number_forms
            })
            return render(request, template, context)
        return redirect('edwoca:work_update', pk = pk)
    else:
        form = WorkForm(instance = work)

        foreign_catalog_number_forms = []
        for foreign_catalog_number in work.foreign_catalog_numbers.all():
            prefix = f'{foreign_catalog_number_string}-{foreign_catalog_number.pk}'
            foreign_catalog_number_form = WorkForeignCatalogNumberForm(instance = foreign_catalog_number, prefix = prefix)
            foreign_catalog_number_forms += [ foreign_catalog_number_form ]

        context.update({
            'form': form,
            'foreign_catalog_number_forms': foreign_catalog_number_forms
        })
        return render(request, template, context)


class WorkDeleteView(EntityMixin, DeleteView):
    model = Work
    success_url = reverse_lazy('edwoca:index')
    template_name = 'edwoca/delete.html'
    context_object_name = 'work'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        return context


def work_title(request, pk):
    work = get_object_or_404(Work, pk = pk)
    template = 'edwoca/work_title.html'
    add_alternative_title_string = 'add-alternative-title'
    remove_alternative_title_string = 'remove-alternative-title'

    context = {
        'object': work,
        'entity_type': 'work',
        'add_alternative_title_string': add_alternative_title_string,
        'remove_alternative_title_string': remove_alternative_title_string
    }

    def get_alternative_title_form_prefix(title):
        return f'alternative-title-{title.pk}'

    if request.method == 'POST':
        title_form = WorkTitleForm(request.POST, instance = work)

        if add_alternative_title_string in request.POST:
            AlternativeWorkTitle.objects.create(work = work)

        if remove_alternative_title_string in request.POST:
            alternative_title_id = request.POST.get(remove_alternative_title_string)
            alternative_title = get_object_or_404(AlternativeWorkTitle, pk = alternative_title_id)
            alternative_title.delete()

        alternative_title_forms = []
        for alternative_title in work.alternative_titles.all():
            prefix = get_alternative_title_form_prefix(alternative_title)
            alternative_title_form = AlternativeWorkTitleForm(request.POST, instance = alternative_title, prefix = prefix)
            alternative_title_forms += [ alternative_title_form ]

        all_forms = alternative_title_forms + [ title_form ]

        if all(f.is_valid() for f in all_forms):
            for f in all_forms:
                f.save()
        else:
            context.update({
                'form': title_form,
                'alternative_title_forms': alternative_title_forms
            })
            return render(request, template, context)
        return redirect('edwoca:work_title', pk = pk)

    else:
        title_form = WorkTitleForm(instance = work)

        alternative_title_forms = []
        for alternative_title in work.alternative_titles.all():
            prefix = get_alternative_title_form_prefix(alternative_title)
            alternative_title_form = AlternativeWorkTitleForm(instance = alternative_title, prefix = prefix)
            alternative_title_forms += [ alternative_title_form ]

        context.update({
            'form': title_form,
            'alternative_title_forms': alternative_title_forms
        })
        return render(request, template, context)


def work_relations(request, pk):
    path = 'edwoca/work_relations.html'
    remove_from_collection_string = 'remove-from-collection'
    work = get_object_or_404(Work, pk=pk)

    context = {
        'object': work,
        'remove_from_collection_string': remove_from_collection_string,
        'entity_type': 'work'
    }

    if request.method == 'POST':
        form = WorkRelationsForm(request.POST, instance = work)

        if remove_from_collection_string in request.POST:
            work.parent_work = None

        if form.is_valid():
            form.save()
        else:
            context.update({
                'form': form
            })
            return render(request, path, context)

        return redirect('edwoca:work_relations', pk = work.pk)

    else:
        form = WorkRelationsForm(instance = work)

        context.update({
            'form': form
        })

        return render(request, path, context)


class WorkSearchView(EdwocaSearchView):
    model = Work

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = _('works')
        return context


class WorkContributorsUpdateView(EntityMixin, ContributorsUpdateView):
    model = Work
    form_class = WorkContributorForm
    include_corporations = True


class WorkContributorAddView(ContributorAddView):
    model = WorkContributor


class WorkCorporationContributorAddView(ContributorAddView):
    model = WorkContributor
    contributor_type = 'corporation'


class WorkContributorRemoveView(DeleteView):
    model = WorkContributor

    def get_success_url(self):
        return reverse_lazy('edwoca:work_contributors', kwargs={'pk': self.object.work.id})


class WorkHistoryUpdateView(EventHistoryUpdateView):
    model = Work
    form_class = WorkHistoryForm
    history_url_name = 'edwoca:work_history'


class WorkBibliographyUpdateView(EntityMixin, UpdateView):
    model = Work
    form_class = WorkBibForm
    property = 'bib'
    template_name = 'edwoca/bib_update.html'

    def get_success_url(self):
        return reverse_lazy('edwoca:work_bibliography', kwargs = {'pk': self.object.id})

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        zotitem_search_form = EdwocaSearchForm(self.request.GET or None, prefix='zotitem')
        context['zotitem_searchform'] = zotitem_search_form
        context['show_zotitem_search_form'] = True

        if zotitem_search_form.is_valid() and zotitem_search_form.cleaned_data.get('q'):
            context['zotitem_query'] = zotitem_search_form.cleaned_data.get('q')
            context["found_bibs"] = zotitem_search_form.search().models(ZotItem)

        letter_search_form = EdwocaSearchForm(self.request.GET or None, prefix='letter')
        context['letter_searchform'] = letter_search_form
        context['show_letter_search_form'] = True

        if letter_search_form.is_valid() and letter_search_form.cleaned_data.get('q'):
            context['letter_query'] = letter_search_form.cleaned_data.get('q')
            context["found_letters"] = letter_search_form.search().models(Letter)

        context['entity_type'] = 'work'
        return context


class WorkCommentUpdateView(SimpleFormView):
    model = Work
    property = 'comment'
    template_name = 'edwoca/work_comment.html'


class WorkBibAddView(FormView):
    def post(self, request, *args, **kwargs):
        work_id = self.kwargs['pk']
        zotitem_key = self.kwargs['zotitem_key']
        work = Work.objects.get(pk=work_id)
        zotitem = ZotItem.objects.get(zot_key=zotitem_key)
        WorkBib.objects.get_or_create(work=work, bib=zotitem)
        return redirect(reverse_lazy('edwoca:work_bibliography', kwargs={'pk': work_id}))


class WorkBibDeleteView(DeleteView):
    model = WorkBib

    def get_success_url(self):
        return reverse_lazy('edwoca:work_bibliography', kwargs={'pk': self.object.work.id})


def work_references(request, pk):
    work = get_object_or_404(Work, pk=pk)
    return handle_references(
        request,
        work,
        template='edwoca/work_references.html',
        entity_type='work',
        url_name='edwoca:work_references',
        reference_work_form_class=ReferenceWorkForm,
        comment_form_class=WorkReferenceCommentForm,
        relation_models=WORK_REFERENCE_MODELS
    )


@transaction.atomic
def work_expression_create(request, pk):
    work = get_object_or_404(Work, pk = pk)

    if request.method == 'POST':
        form = ExpressionCreateForm(request.POST)
        if form.is_valid():
            expression = Expression.objects.create(work=work)
            template_manifestation_id = form.cleaned_data.get('template_manifestation')
            if template_manifestation_id:
                template_manifestation = get_object_or_404(
                    Manifestation,
                    pk=template_manifestation_id,
                )
                expression.private_head_comment = template_manifestation.private_head_comment
                expression.save()
                expression.manifestations.add(template_manifestation)
            return redirect('edwoca:work_relations', pk=pk)
        context = {
            'form': form,
            'object': work,
            'page_title': _('create expression'),
            'view_title': _('create expression'),
            'entity_type': 'work',
        }
        return render(request, 'edwoca/create_expression.html', context)

    context = {
        'form': ExpressionCreateForm(),
        'object': work,
        'page_title': _('create expression'),
        'view_title': _('create expression'),
        'entity_type': 'work',
    }
    return render(request, 'edwoca/create_expression.html', context)


def work_person_dedication_add(request, pk):
    work = get_object_or_404(Work, pk=pk)
    WorkPersonDedication.objects.create(work=work)
    return redirect('edwoca:work_title', pk=pk)

def work_corporation_dedication_add(request, pk):
    work = get_object_or_404(Work, pk=pk)
    WorkCorporationDedication.objects.create(work=work)
    return redirect('edwoca:work_title', pk=pk)


def work_person_dedication_delete(request, pk):
    dedication = get_object_or_404(WorkPersonDedication, pk=pk)
    work_pk = dedication.work.pk
    dedication.delete()
    return redirect('edwoca:work_title', pk=work_pk)

def work_corporation_dedication_delete(request, pk):
    dedication = get_object_or_404(WorkCorporationDedication, pk=pk)
    work_pk = dedication.work.pk
    dedication.delete()
    return redirect('edwoca:work_title', pk=work_pk)

def work_person_dedication_add_dedicatee(request, pk, dedication_id, person_id):
    dedication = get_object_or_404(WorkPersonDedication, pk=dedication_id)
    person = get_object_or_404(Person, pk=person_id)
    dedication.dedicatee = person
    dedication.save()
    return redirect('edwoca:work_title', pk=pk)

def work_person_dedication_remove_dedicatee(request, pk, dedication_id):
    dedication = get_object_or_404(WorkPersonDedication, pk=dedication_id)
    dedication.dedicatee = None
    dedication.save()
    return redirect('edwoca:work_title', pk=pk)

def work_corporation_dedication_add_dedicatee(request, pk, dedication_id, corporation_id):
    dedication = get_object_or_404(WorkCorporationDedication, pk=dedication_id)
    corporation = get_object_or_404(Corporation, pk=corporation_id)
    dedication.dedicatee = corporation
    dedication.save()
    return redirect('edwoca:work_title', pk=pk)

def work_corporation_dedication_remove_dedicatee(request, pk, dedication_id):
    dedication = get_object_or_404(WorkCorporationDedication, pk=dedication_id)
    dedication.dedicatee = None
    dedication.save()
    return redirect('edwoca:work_title', pk=pk)

def work_dedication_add_place(request, pk, dedication_id, place_id):
    # This is a bit tricky, as we don't know if it's a person or corporation dedication.
    # We will try to get the person dedication first, and if it fails, we get the corporation dedication.
    try:
        dedication = WorkPersonDedication.objects.get(pk=dedication_id)
    except WorkPersonDedication.DoesNotExist:
        dedication = get_object_or_404(WorkCorporationDedication, pk=dedication_id)
    place = get_object_or_404(Place, pk=place_id)
    dedication.place = place
    dedication.save()
    return redirect('edwoca:work_title', pk=pk)


def work_dedication_remove_place(request, pk, dedication_id):
    # This is a bit tricky, as we don't know if it's a person or corporation dedication.
    # We will try to get the person dedication first, and if it fails, we get the corporation dedication.
    try:
        dedication = WorkPersonDedication.objects.get(pk=dedication_id)
    except WorkPersonDedication.DoesNotExist:
        dedication = get_object_or_404(WorkCorporationDedication, pk=dedication_id)
    dedication.place = None
    dedication.save()
    return redirect('edwoca:work_title', pk=pk)

def work_letter_add(request, pk, letter_pk):
    work = get_object_or_404(Work, pk=pk)
    letter = get_object_or_404(Letter, pk=letter_pk)
    letter.work.add(work)
    return redirect('edwoca:work_bibliography', pk=pk)

def work_letter_remove(request, pk, letter_pk):
    work = get_object_or_404(Work, pk=pk)
    letter = get_object_or_404(Letter, pk=letter_pk)
    work.letters.remove(letter)
    return redirect('edwoca:work_bibliography', pk=pk)
