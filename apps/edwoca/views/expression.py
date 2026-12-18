from .base import *
from .references import (
    EXPRESSION_REFERENCE_MODELS,
    handle_references,
)
from ..models import Expression, IndexNumber, Manifestation, Meter
from django.http import Http404
from django.shortcuts import get_object_or_404, render
from ..forms.expression import *
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.utils.translation import gettext_lazy as _
from django.views.generic import DeleteView
from django.views.generic.edit import CreateView, UpdateView
from django.views.generic.detail import DetailView
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.db import transaction
from urllib.parse import urlencode

from liszt_util.tools import swap_order


class ExpressionDetailView(EntityMixin, DetailView):
    model = Expression


class ExpressionListView(EdwocaListView):
    model = Expression

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = _('expressions')
        return context


class ExpressionSearchView(EdwocaSearchView):
    model = Expression

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = _('expressions')
        return context


@transaction.atomic
def expression_create(request):
    if request.method == 'POST':
        form = ExpressionCreateForm(request.POST)
        if form.is_valid():
            expression = Expression.objects.create()
            template_manifestation_id = form.cleaned_data.get(
                'template_manifestation'
            )
            if template_manifestation_id:
                template_manifestation = get_object_or_404(
                    Manifestation,
                    pk=template_manifestation_id,
                )
                expression.private_head_comment = (
                    template_manifestation.private_head_comment
                )
                expression.save()
                expression.manifestations.add(template_manifestation)
            return redirect('edwoca:expression_update', pk=expression.pk)
        context = {
            'form': form,
            'page_title': _('create expression'),
            'view_title': _('create expression'),
        }
        return render(request, 'edwoca/create_expression.html', context)

    context = {
        'form': ExpressionCreateForm(),
        'page_title': _('create expression'),
        'view_title': _('create expression'),
    }
    return render(request, 'edwoca/create_expression.html', context)


class ExpressionCreateView(EntityMixin, CreateView):
    model = Expression
    form_class = ExpressionForm
    template_name = 'edwoca/create.html'

    def get_success_url(self):
        return reverse_lazy('edwoca:expression_update', kwargs = {'pk': self.object.id})

    def form_valid(self, form):
        self.object = form.save(commit=False)
        self.object.work = Work.objects.get(id=self.kwargs['work_id'])
        #title_formset = ExpressionTitleFormSet(self.request.POST, self.request.FILES, instance=self.object)

        if title_formset.is_valid():
            self.object.save()
            title_formset.save()
            return redirect(self.get_success_url())
        else:
            self.object = None
            return self.form_invalid(form, title_formset=title_formset)

    def form_invalid(self, form, title_formset=None):
        context = self.get_context_data(form=form, title_formset=title_formset)
        return self.render_to_response(context)


def expression_update(request, pk):
    expression = get_object_or_404(Expression, pk=pk)
    add_tag_string = 'add-tag'
    add_work_string = 'add-work'
    remove_tag_string = 'remove-tag'
    foreign_catalog_number_string = 'foreign-catalog-number'
    add_foreign_catalog_number_string = f'add-{foreign_catalog_number_string}'
    remove_foreign_catalog_number_string = f'remove-{foreign_catalog_number_string}'
    remove_manifestation_string = 'remove-manifestation'
    template = 'edwoca/expression_update.html'

    context = {
        'object': expression,
        'add_tag_string': add_tag_string,
        'add_work_string': add_work_string,
        'remove_tag_string': remove_tag_string,
        'add_foreign_catalog_number_string': add_foreign_catalog_number_string,
        'remove_foreign_catalog_number_string': remove_foreign_catalog_number_string,
        'remove_manifestation_string': remove_manifestation_string,
        'manuscripts': expression.manifestations.filter(is_singleton=True),
        'prints': expression.manifestations.filter(is_singleton=False),
        'entity_type': 'expression',
        'tags': Tag.objects.all()
    }

    if request.method == 'POST':
        if add_work_string in request.POST:
            work = Work.objects.create(
                working_title = expression.working_title
            )
            expression.work = work
            expression.save()

        if add_foreign_catalog_number_string in request.POST:
            ExpressionForeignCatalogNumber.objects.create(expression = expression)

        if remove_foreign_catalog_number_string in request.POST:
            catalog_number_pk = request.POST.get(remove_foreign_catalog_number_string)
            catalog_number = get_object_or_404(ExpressionForeignCatalogNumber, pk = catalog_number_pk)
            catalog_number.delete()

        if add_tag_string in request.POST:
            tag_pk = request.POST.get(add_tag_string)
            tag = get_object_or_404(Tag, pk = tag_pk)
            tag.expressions.add(expression)
            tag.save()

        if remove_tag_string in request.POST:
            tag_pk = request.POST.get(remove_tag_string)
            tag = get_object_or_404(Tag, pk = tag_pk)
            tag.expressions.remove(expression)
            tag.save()

        if remove_manifestation_string in request.POST:
            manifestation_pk = request.POST.get(remove_manifestation_string)
            manifestation = get_object_or_404(
                expression.manifestations,
                pk=manifestation_pk,
            )
            expression.manifestations.remove(manifestation)

        form = ExpressionForm(request.POST, instance=expression)

        foreign_catalog_number_forms = []
        for foreign_catalog_number in expression.foreign_catalog_numbers.all():
            prefix = f'{foreign_catalog_number_string}-{foreign_catalog_number.pk}'
            foreign_catalog_number_form = ExpressionForeignCatalogNumberForm(request.POST, instance = foreign_catalog_number, prefix = prefix)
            foreign_catalog_number_forms += [ foreign_catalog_number_form ]

        all_forms = foreign_catalog_number_forms + [ form ]
        if all(f.is_valid() for f in all_forms):
            for form in all_forms:
                form.save()
        else:
            context.update({
                'form': form,
                'foreign_catalog_number_forms': foreign_catalog_number_forms
            })
            return render(request, template, context)

        return redirect('edwoca:expression_update', pk=pk)
    else:
        form = ExpressionForm(instance=expression)

        foreign_catalog_number_forms = []
        for foreign_catalog_number in expression.foreign_catalog_numbers.all():
            prefix = f'{foreign_catalog_number_string}-{foreign_catalog_number.pk}'
            foreign_catalog_number_form = ExpressionForeignCatalogNumberForm(instance = foreign_catalog_number, prefix = prefix)
            foreign_catalog_number_forms += [ foreign_catalog_number_form ]

        context.update({
            'form': form,
            'foreign_catalog_number_forms': foreign_catalog_number_forms
        })
        return render(request, template, context)


def index_number_create(request, pk):
    expression = get_object_or_404(Expression, pk=pk)
    IndexNumber.objects.create(expression=expression, number='(neu)')
    return redirect('edwoca:expression_update', pk=pk)

@require_POST
def expression_swap_view(request, pk, direction):
    expression = get_object_or_404(Expression, pk=pk)
    success = swap_order(expression, direction)

    if not success:
        messages.error(request, "Element steht am Anfang oder Ende der Liste")

    work = expression.work

    context = {'object': work}

    return render(
        request,
        'edwoca/partials/work/expression_list.html',
        context
    )

class IndexNumberDeleteView(DeleteView):
    model = IndexNumber

    def get_success_url(self):
        return reverse_lazy('edwoca:expression_update', kwargs={'pk': self.object.expression.id})


def expression_title(request, pk):
    expression = get_object_or_404(Expression, pk = pk)
    template = 'edwoca/expression_title.html'

    context = {
        'object': expression,
        'entity_type': 'expression'
    }

    def get_alternative_title_form_prefix(title):
        return f'alternative-title-{title.pk}'

    if request.method == 'POST':
        title_form = ExpressionTitleForm(request.POST, instance = expression)

        if title_form.is_valid():
            title_form.save()
        else:
            context.update({
                'form': title_form,
            })
            return render(request, template, context)
        return redirect('edwoca:expression_title', pk = pk)

    else:
        title_form = ExpressionTitleForm(instance = expression)

        context.update({
            'form': title_form,
        })
        return render(request, template, context)


class ExpressionContributorsUpdateView(EntityMixin, ContributorsUpdateView):
    model = Expression
    form_class = ExpressionContributorForm


class ExpressionContributorAddView(ContributorAddView):
    model = ExpressionContributor


class ExpressionContributorRemoveView(DeleteView):
    model = ExpressionContributor

    def get_success_url(self):
        return reverse_lazy('edwoca:expression_contributors', kwargs={'pk': self.object.expression.id})


def expression_relations(request, pk):
    path = 'edwoca/expression_relations.html'
    remove_from_collection_string = 'remove-from-collection'
    expression = get_object_or_404(Expression, pk=pk)

    context = {
        'object': expression,
        'remove_from_collection_string': remove_from_collection_string,
        'entity_type': 'expression'
    }

    if request.method == 'POST':
        form = ExpressionRelationsForm(request.POST, instance = expression)

        if remove_from_collection_string in request.POST:
            expression.parent_expression = None

        if form.is_valid():
            form.save()
        else:
            context.update({
                'form': form
            })
            return render(request, path, context)

        return redirect('edwoca:expression_relations', pk = expression.pk)

    else:
        form = ExpressionRelationsForm(instance = expression)

        context.update({
            'form': form
        })

        return render(request, path, context)


def expression_references(request, pk):
    expression = get_object_or_404(Expression, pk=pk)
    return handle_references(
        request,
        expression,
        template='edwoca/expression_references.html',
        entity_type='expression',
        url_name='edwoca:expression_references',
        reference_work_form_class=ExpressionReferenceWorkForm,
        comment_form_class=ExpressionReferenceCommentForm,
        relation_models=EXPRESSION_REFERENCE_MODELS
    )


class RelatedExpressionAddView(RelatedEntityAddView):
    template_name = 'edwoca/expression_relations.html'
    model = RelatedExpression


class RelatedExpressionRemoveView(DeleteView):
    model = RelatedExpression

    def get_success_url(self):
        return reverse_lazy('edwoca:expression_relations', kwargs={'pk': self.object.source_work.id})


class ExpressionHistoryUpdateView(EventHistoryUpdateView):
    model = Expression
    form_class = ExpressionHistoryForm
    history_url_name = 'edwoca:expression_history'


class ExpressionCategorisationUpdateView(EntityMixin, UpdateView):
    template_name = 'edwoca/expression_categorisation.html'
    model = Expression
    fields = []


class ExpressionMediumofperformanceUpdateView(EntityMixin, UpdateView):
    template_name = 'edwoca/expression_mediumofperformance.html'
    model = Expression
    fields = []


def expression_movements(request, pk):
    def get_movement_prefix(pk):
        return f'movement-{pk}'

    def get_meter_prefix(pk):
        return f'meter-{pk}'

    expression = get_object_or_404(Expression, pk = pk)
    template = 'edwoca/expression_movements.html'
    add_movement_string = 'add-movement'
    delete_movement_string = 'delete-movement'
    add_meter_string = 'add-meter'
    delete_meter_string = 'delete-meter'
    open_collapse_string = 'open-collapse'

    def get_open_collapse_ids(data):
        open_ids = set()
        for value in data.getlist(open_collapse_string):
            try:
                open_ids.add(int(value))
            except (TypeError, ValueError):
                continue
        return open_ids

    open_collapse_ids = get_open_collapse_ids(
        request.POST if request.method == 'POST' else request.GET
    )

    context = {
        'object': expression,
        'entity_type': 'expression',
        'add_movement_string': add_movement_string,
        'delete_movement_string': delete_movement_string,
        'add_meter_string': add_meter_string,
        'delete_meter_string': delete_meter_string,
        'open_collapse_string': open_collapse_string,
        'open_collapse_ids': open_collapse_ids
    }

    def build_movement_sections(data = None):
        sections = []

        for movement in expression.movements.all():
            meter_forms = []
            for meter in movement.meters.all():
                prefix = get_meter_prefix(meter.pk)
                if data is not None:
                    meter_forms.append(MeterForm(data, instance = meter, prefix = prefix))
                else:
                    meter_forms.append(MeterForm(instance = meter, prefix = prefix))

            prefix = get_movement_prefix(movement.pk)
            if data is not None:
                form = MovementForm(data, instance = movement, prefix = prefix)
            else:
                form = MovementForm(instance = movement, prefix = prefix)

            sections.append({
                'movement': movement,
                'form': form,
                'meter_forms': meter_forms
            })

        return sections

    if request.method == 'POST':
        if add_movement_string in request.POST:
            Movement.objects.create(expression = expression)

        if delete_movement_string in request.POST:
            movement_pk = request.POST.get(delete_movement_string, None)
            movement = get_object_or_404(Movement, pk = movement_pk, expression = expression)
            movement.delete()

        if add_meter_string in request.POST:
            movement_pk = request.POST.get(add_meter_string, None)
            movement = get_object_or_404(Movement, pk = movement_pk, expression = expression)
            Meter.objects.create(movement = movement)

        if delete_meter_string in request.POST:
            meter_pk = request.POST.get(delete_meter_string, None)
            meter = get_object_or_404(Meter, pk = meter_pk, movement__expression = expression)
            meter.delete()

        movement_sections = build_movement_sections(request.POST)
        all_forms = []
        for section in movement_sections:
            all_forms.append(section['form'])
            all_forms.extend(section['meter_forms'])

        if all(f.is_valid() for f in all_forms):
            for f in all_forms:
                f.save()
        else:
            context.update({'movement_sections': movement_sections})
            return render(request, template, context)

        url = str(reverse_lazy('edwoca:expression_movements', kwargs={'pk': expression.pk}))
        existing_open_ids = expression.movements.filter(
            pk__in = open_collapse_ids
        ).values_list('pk', flat = True)
        params = urlencode([
            (open_collapse_string, movement_pk)
            for movement_pk in sorted(existing_open_ids)
        ])
        if params:
            url = f'{url}?{params}'
        return redirect(url)

    else:
        movement_sections = build_movement_sections()
        context.update({'movement_sections': movement_sections})
        return render(request, template, context)


@require_POST
def meter_set_symbol(request, pk, symbol):
    meter = get_object_or_404(Meter, pk = pk)

    if symbol == 'clear':
        meter.symbol = None
    elif symbol == 'common':
        meter.symbol = Meter.Symbol.COMMON
        meter.numerator = 0
        meter.denominator = 0
    elif symbol == 'cut':
        meter.symbol = Meter.Symbol.CUT
        meter.numerator = 0
        meter.denominator = 0
    else:
        raise Http404

    meter.save()

    meter_form = MeterForm(instance = meter, prefix = f'meter-{meter.pk}')
    return render(request, 'edwoca/partials/expression/meter_form.html', {
        'meter_form': meter_form,
        'delete_meter_string': 'delete-meter'
    })


class ExpressionCommentUpdateView(EntityMixin, UpdateView):
    model = Expression
    form_class = ExpressionCommentForm
    template_name = 'edwoca/expression_comment.html'

    def get_success_url(self):
        return reverse_lazy('edwoca:expression_comment', kwargs={'pk': self.object.pk})


class ExpressionDeleteView(EntityMixin, DeleteView):
    model = Expression
    template_name = 'edwoca/delete.html'

    def get_success_url(self):
        if self.object.work:
            return reverse_lazy('edwoca:work_update', kwargs={'pk': self.object.work.id})
        return reverse_lazy('edwoca:expression_list')
