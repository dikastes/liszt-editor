from django.forms import ModelForm, inlineformset_factory
from liszt_util.forms.forms import GenericAsDaisyMixin
from liszt_util.forms.layouts import Layouts

from .models import (
    Genre,
    Instrument,
    MediumOfPerformance,
    MediumOfPerformanceInstrument,
    Work,
)
from .widgets import DmadWorkSearchWidget, SubjectTermSearchWidget


class DmontModelForm(GenericAsDaisyMixin, ModelForm):
    layout = Layouts.LABEL_OUTSIDE


class GenreForm(DmontModelForm):
    class Meta:
        model = Genre
        fields = ['genre_name', 'definition', 'dmad_genre', 'parent']
        widgets = {
            'dmad_genre': SubjectTermSearchWidget(),
        }


class InstrumentForm(DmontModelForm):
    class Meta:
        model = Instrument
        fields = ['name', 'definition', 'abbreviation', 'dmad_instrument', 'parent']
        widgets = {
            'dmad_instrument': SubjectTermSearchWidget(),
        }


class WorkForm(DmontModelForm):
    class Meta:
        model = Work
        fields = ['name', 'definition', 'category', 'dmad_work']
        widgets = {
            'dmad_work': DmadWorkSearchWidget(),
        }


class MediumOfPerformanceForm(DmontModelForm):
    class Meta:
        model = MediumOfPerformance
        fields = ['name', 'dmad_medium_of_performance_type', 'parent']
        widgets = {
            'dmad_medium_of_performance_type': SubjectTermSearchWidget(),
        }


class MediumOfPerformanceInstrumentForm(DmontModelForm):
    class Meta:
        model = MediumOfPerformanceInstrument
        fields = ['instrument', 'quantity', 'tuning', 'parent']


MediumOfPerformanceInstrumentFormSet = inlineformset_factory(
    MediumOfPerformance,
    MediumOfPerformanceInstrument,
    form=MediumOfPerformanceInstrumentForm,
    extra=0,
    can_delete=False
)
