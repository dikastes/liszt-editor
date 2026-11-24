from .base import *
from ..models import Expression, IndexNumber
from django.shortcuts import get_object_or_404, render
from ..forms.expression import *
from django.forms.models import formset_factory
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.utils.translation import gettext_lazy as _
from django.views.generic import DeleteView
from django.views.generic.edit import CreateView, UpdateView
from django.views.generic.detail import DetailView
from django.views.decorators.http import require_POST
from django.contrib import messages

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


class ExpressionCreateView(EntityMixin, CreateView):
    model = Expression
    form_class = ExpressionForm
    template_name = 'edwoca/create.html'

    def get_success_url(self):
        return reverse_lazy('edwoca:expression_update', kwargs = {'pk': self.object.id})

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if 'title_formset' not in context:
            if self.request.POST:
                context['title_formset'] = ExpressionTitleFormSet(self.request.POST, self.request.FILES)
            else:
                ExpressionTitleFormSet.can_delete = False
                context['title_form_set'] = ExpressionTitleFormSet()
        return context

    def form_valid(self, form):
        self.object = form.save(commit=False)
        self.object.work = Work.objects.get(id=self.kwargs['work_id'])
        title_formset = ExpressionTitleFormSet(self.request.POST, self.request.FILES, instance=self.object)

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
    context = {
        'object': expression,
        'entity_type': 'expression'
    }

    if request.method == 'POST':
        form = ExpressionForm(request.POST, instance=expression)
        if form.is_valid():
            form.save()

        for index_number in expression.index_numbers.all():
            prefix = f'index_number_{index_number.id}'
            index_number_form = IndexNumberForm(request.POST, instance=index_number, prefix=prefix)
            if index_number_form.is_valid():
                index_number_form.save()

        return redirect('edwoca:expression_update', pk=pk)
    else:
        form = ExpressionForm(instance=expression)
        index_number_forms = []
        for index_number in expression.index_numbers.all():
            prefix = f'index_number_{index_number.id}'
            index_number_forms.append(IndexNumberForm(instance=index_number, prefix=prefix))

    context['form'] = form
    context['index_number_forms'] = index_number_forms
    return render(request, 'edwoca/expression_update.html', context)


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



class ExpressionTitleUpdateView(EntityMixin, TitleUpdateView):
    model = Expression
    form_class = ExpressionTitleFormSet
    formset_property = 'titles'
    template_name = 'edwoca/expression_title.html'

    def get_success_url(self):
        return reverse_lazy('edwoca:expression_title', kwargs = {'pk': self.object.id})


class ExpressionContributorsUpdateView(EntityMixin, ContributorsUpdateView):
    model = Expression
    form_class = ExpressionContributorForm


class ExpressionContributorAddView(ContributorAddView):
    model = ExpressionContributor


class ExpressionContributorRemoveView(DeleteView):
    model = ExpressionContributor

    def get_success_url(self):
        return reverse_lazy('edwoca:expression_contributors', kwargs={'pk': self.object.expression.id})


class ExpressionRelationsUpdateView(EntityMixin, RelationsUpdateView):
    template_name = 'edwoca/expression_relations.html'
    model = Expression
    form_class = RelatedExpressionForm


class RelatedExpressionAddView(RelatedEntityAddView):
    template_name = 'edwoca/expression_relations.html'
    model = RelatedExpression


class RelatedExpressionRemoveView(DeleteView):
    model = RelatedExpression

    def get_success_url(self):
        return reverse_lazy('edwoca:expression_relations', kwargs={'pk': self.object.source_work.id})


class ExpressionHistoryUpdateView(EntityMixin, UpdateView):
    model = Expression
    form_class = ExpressionHistoryForm
    template_name = 'edwoca/simple_form.html'

    def get_success_url(self):
        return reverse_lazy('edwoca:expression_history', kwargs={'pk': self.object.pk})


class ExpressionCategorisationUpdateView(EntityMixin, UpdateView):
    template_name = 'edwoca/expression_categorisation.html'
    model = Expression
    fields = []


class ExpressionMediumofperformanceUpdateView(EntityMixin, UpdateView):
    template_name = 'edwoca/expression_mediumofperformance.html'
    model = Expression
    fields = []


# probably make this a function
class ExpressionMovementsUpdateView(EntityMixin, FormsetUpdateView):
    model = Expression
    form_class = MovementFormSet
    template_name = 'edwoca/expression_movement.html'
    formset_property = 'movements'

    def get_success_url(self):
        return reverse_lazy('edwoca:expression_movement', kwargs={'pk': self.object.pk})


class ExpressionCommentUpdateView(EntityMixin, UpdateView):
    model = Expression
    form_class = ExpressionCommentForm
    template_name = 'edwoca/simple_form.html'

    def get_success_url(self):
        return reverse_lazy('edwoca:expression_comment', kwargs={'pk': self.object.pk})


class ExpressionDeleteView(EntityMixin, DeleteView):
    model = Expression
    template_name = 'edwoca/delete.html'

    def get_success_url(self):
        if self.object.work:
            return reverse_lazy('edwoca:work_update', kwargs={'pk': self.object.work.id})
        return reverse_lazy('edwoca:expression_list')
