from .base import EdwocaListView, EntityMixin
from ..models import Work, Expression, Manifestation, Item, Tag
from django.views.generic.edit import UpdateView, CreateView
from django.views.generic import DeleteView
from django.utils.translation import gettext_lazy as _
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from ..forms.base import TagForm


class TagCreateView(CreateView):
    model = Tag
    form_class = TagForm
    template_name = 'edwoca/simple_form.html'

    def get_success_url(self):
        return reverse_lazy('edwoca:tag_update', kwargs={'pk': self.object.pk})


class TagListView(EdwocaListView):
    model = Tag

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = _('expressions')
        return context

    def get_context_data(request, *args, **kwargs):
        context = super().get_context_data(*args, **kwargs)
        context['list_entity_type'] = 'tag'
        return context


class TagUpdateView(EntityMixin, UpdateView):
    model = Tag
    template_name = 'edwoca/simple_form.html'
    form_class = TagForm


class BaseTagListView(EdwocaListView):
    template_name = 'edwoca/related_list.html'

    def dispatch(self, request, *args, **kwargs):
        self.tag = get_object_or_404(Tag, pk = kwargs['pk'])
        return super().dispatch(request, *args, **kwargs)

    def get_queryset(self):
        return super().get_queryset().filter(tags=self.tag)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['entity_type'] = 'tag'
        context['object'] = self.tag
        return context


class TagWorksListView(BaseTagListView):
    model = Work

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = _('works')
        return context

class TagExpressionsListView(BaseTagListView):
    model = Expression

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = _('expressions')
        return context

class TagManifestationsListView(BaseTagListView):
    model = Manifestation

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = _('manifestations')
        return context

class TagItemsListView(BaseTagListView):
    model = Item

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = _('items')
        return context

class TagDeleteView(DeleteView):
    model = Tag
    template_name = 'edwoca/delete.html'
    success_url = reverse_lazy('edwoca:tag_list')

