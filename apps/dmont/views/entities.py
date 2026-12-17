from django.db import transaction
from django.shortcuts import get_object_or_404, redirect

from ..forms import (
    GenreForm,
    InstrumentForm,
    MediumOfPerformanceForm,
    MediumOfPerformanceInstrumentForm,
    MediumOfPerformanceInstrumentFormSet,
    WorkForm,
)
from ..models import (
    Genre,
    Instrument,
    MediumOfPerformance,
    MediumOfPerformanceInstrument,
    Work,
)
from .base import (
    DmontCreateView,
    DmontDeleteView,
    DmontListView,
    DmontSearchView,
    DmontUpdateView,
)


# Genre

class GenreSearchView(DmontSearchView):
    model = Genre


class GenreListView(DmontListView):
    model = Genre


class GenreCreateView(DmontCreateView):
    model = Genre
    form_class = GenreForm


class GenreUpdateView(DmontUpdateView):
    model = Genre
    form_class = GenreForm


class GenreDeleteView(DmontDeleteView):
    model = Genre


# Instrument

class InstrumentSearchView(DmontSearchView):
    model = Instrument


class InstrumentListView(DmontListView):
    model = Instrument


class InstrumentCreateView(DmontCreateView):
    model = Instrument
    form_class = InstrumentForm


class InstrumentUpdateView(DmontUpdateView):
    model = Instrument
    form_class = InstrumentForm


class InstrumentDeleteView(DmontDeleteView):
    model = Instrument


# Work

class WorkSearchView(DmontSearchView):
    model = Work


class WorkListView(DmontListView):
    model = Work


class WorkCreateView(DmontCreateView):
    model = Work
    form_class = WorkForm


class WorkUpdateView(DmontUpdateView):
    model = Work
    form_class = WorkForm


class WorkDeleteView(DmontDeleteView):
    model = Work


# MediumOfPerformance

class MediumOfPerformanceSearchView(DmontSearchView):
    model = MediumOfPerformance


class MediumOfPerformanceListView(DmontListView):
    model = MediumOfPerformance


class MediumOfPerformanceCreateView(DmontCreateView):
    model = MediumOfPerformance
    form_class = MediumOfPerformanceForm


class MediumOfPerformanceUpdateView(DmontUpdateView):
    model = MediumOfPerformance
    form_class = MediumOfPerformanceForm
    formset_class = MediumOfPerformanceInstrumentFormSet
    add_instrument_string = 'add-instrument'
    remove_instrument_string = 'remove-instrument'

    def get_formset(self, data=None):
        return self.formset_class(data, instance=self.object)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if 'formset' not in kwargs:
            context['formset'] = self.get_formset()
        else:
            context['formset'] = kwargs['formset']
        context['add_instrument_string'] = self.add_instrument_string
        context['remove_instrument_string'] = self.remove_instrument_string
        return context

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()

        if self.add_instrument_string in request.POST:
            data = request.POST.copy()
            prefix = self.formset_class.get_default_prefix()
            total_forms = int(data.get(f'{prefix}-TOTAL_FORMS', 0))
            data[f'{prefix}-TOTAL_FORMS'] = str(total_forms + 1)
            return self.render_to_response(self.get_context_data(
                form=self.get_form(),
                formset=self.get_formset(data=data),
            ))

        if self.remove_instrument_string in request.POST:
            assignment = get_object_or_404(
                MediumOfPerformanceInstrument,
                pk=request.POST.get(self.remove_instrument_string),
                medium_of_performance=self.object,
            )
            assignment.delete()
            return redirect(self.get_success_url())

        form = self.get_form()
        formset = self.get_formset(data=request.POST)

        if form.is_valid() and formset.is_valid():
            with transaction.atomic():
                self.object = form.save()
                formset.instance = self.object
                formset.save()
            return redirect(self.get_success_url())

        return self.render_to_response(
            self.get_context_data(form=form, formset=formset)
        )


class MediumOfPerformanceDeleteView(DmontDeleteView):
    model = MediumOfPerformance


# MediumOfPerformanceInstrument

class MediumOfPerformanceInstrumentSearchView(DmontSearchView):
    model = MediumOfPerformanceInstrument


class MediumOfPerformanceInstrumentListView(DmontListView):
    model = MediumOfPerformanceInstrument


class MediumOfPerformanceInstrumentCreateView(DmontCreateView):
    model = MediumOfPerformanceInstrument
    form_class = MediumOfPerformanceInstrumentForm


class MediumOfPerformanceInstrumentUpdateView(DmontUpdateView):
    model = MediumOfPerformanceInstrument
    form_class = MediumOfPerformanceInstrumentForm


class MediumOfPerformanceInstrumentDeleteView(DmontDeleteView):
    model = MediumOfPerformanceInstrument
