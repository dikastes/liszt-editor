import json

from django import forms
from django.urls import reverse
from django.utils.html import format_html
from dmad_on_django.models import SubjectTerm, Work as DmadWork


class DmontSearchWidget(forms.Widget):
    """Render an HTMX-powered search field for a foreign key."""

    model = None
    search_url_name = None
    placeholder = ''

    def get_label(self, value):
        if not value:
            return ''
        try:
            obj = self.model.objects.filter(pk=value).first()
        except (TypeError, ValueError):
            return ''
        return str(obj) if obj else ''

    def get_search_placeholder(self):
        return self.placeholder

    def render(self, name, value, attrs=None, renderer=None):
        attrs = attrs or {}
        field_id = attrs.get('id') or f'id_{name}'
        search_id = f'{field_id}_search'
        results_id = f'{field_id}-results'
        hx_vals = json.dumps({'field_name': name})

        return format_html(
            '<div class="w-full">'
            '<input type="hidden" name="{}" id="{}" value="{}">'
            '<input type="text" name="q" id="{}" value="{}" autocomplete="off" '
            'class="input input-bordered border-black bg-white w-full" '
            'placeholder="{}" hx-get="{}" hx-trigger="input changed delay:300ms" '
            'hx-target="#{}" hx-vals="{}">'
            '<div id="{}" class="w-full"></div>'
            '</div>',
            name,
            field_id,
            value or '',
            search_id,
            self.get_label(value),
            self.get_search_placeholder(),
            reverse(self.search_url_name),
            results_id,
            hx_vals,
            results_id,
        )


class SubjectTermSearchWidget(DmontSearchWidget):
    """Render an HTMX-powered search field for a SubjectTerm foreign key."""

    model = SubjectTerm
    search_url_name = 'dmont:subject_term_search'
    placeholder = SubjectTerm.get_search_placeholder()


class DmadWorkSearchWidget(DmontSearchWidget):
    """Render an HTMX-powered search field for a DMAD work foreign key."""

    model = DmadWork
    search_url_name = 'dmont:dmad_work_search'
    placeholder = DmadWork.get_search_placeholder()
