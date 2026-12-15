from django.forms import ModelForm, inlineformset_factory
from liszt_util.forms.forms import GenericAsDaisyMixin
from liszt_util.forms.layouts import Layouts

from .models import (
    Genre,
    Instrument,
    MediumOfPerformance,
    MediumOfPerformanceInstrument,
)
from .widgets import SubjectTermSearchWidget


class DmontModelForm(GenericAsDaisyMixin, ModelForm):
    layout = Layouts.LABEL_OUTSIDE


class GenreForm(DmontModelForm):
    class Meta:
        model = Genre
        fields = ['genre_name', 'definition', 'dmad_genre']
        widgets = {
            'dmad_genre': SubjectTermSearchWidget(),
        }


class InstrumentForm(DmontModelForm):
    class Meta:
        model = Instrument
        fields = ['name', 'definition', 'abbreviation', 'dmad_instrument']
        widgets = {
            'dmad_instrument': SubjectTermSearchWidget(),
        }


class MediumOfPerformanceForm(DmontModelForm):
    class Meta:
        model = MediumOfPerformance
        fields = ['name']


class MediumOfPerformanceInstrumentForm(DmontModelForm):
    class Meta:
        model = MediumOfPerformanceInstrument
        fields = ['instrument', 'quantity']


MediumOfPerformanceInstrumentFormSet = inlineformset_factory(
    MediumOfPerformance,
    MediumOfPerformanceInstrument,
    form=MediumOfPerformanceInstrumentForm,
    extra=0,
    can_delete=False
)
