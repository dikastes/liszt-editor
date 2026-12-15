from django.conf import settings
from django.forms import ModelForm, Select, HiddenInput, ChoiceField, DateField, CharField, TypedChoiceField, BooleanField, RadioSelect, CheckboxInput, SelectDateWidget, TextInput
from django.utils.translation import gettext_lazy as _
from django.utils.safestring import mark_safe
from dominate.tags import div, label, span
from dominate.util import raw
from dmad_on_django.models import Period

from .base import SimpleFormMixin, DateFormMixin
from ..models.event import Event, EventContributor


class EventForm(DateFormMixin, ModelForm, SimpleFormMixin):
    kwargs = {
            'years': range(settings.EDWOCA_FIXED_DATES['birth']['year'], 1900),
            'attrs': {
                'class': SimpleFormMixin.select_classes,
                'form': 'form'
            }
        }
    imprecision = ChoiceField(
            choices = Period.Imprecision,
            label = _('imprecision'),
            widget = Select(attrs = {
                    'class': SimpleFormMixin.select_classes,
                    'form': 'form'
                }),
            required = False
        )
    time_mode = ChoiceField(
            choices = Period.TimeMode,
            label = _('time mode'),
            widget = Select(attrs = {
                    'class': SimpleFormMixin.select_classes,
                    'form': 'form'
                }),
            required = False
        )
    start_qualifier = ChoiceField(
            label = _('not before mode'),
            choices = Period.StartQualifier,
            widget = Select(attrs = {
                    'class': 'select border border-black bg-white w-40',
                    'form': 'form'
                }),
            required = False
        )
    end_qualifier = ChoiceField(
            label = _('not after mode'),
            choices = Period.EndQualifier,
            widget = Select(attrs = {
                    'class': 'select border border-black bg-white w-40',
                    'form': 'form'
                }),
            required = False
        )
    not_before = DateField(
            label = _('start'),
            widget = SelectDateWidget(**kwargs),
            required = False
        )
    not_after = DateField(
            label = _('end'),
            widget = SelectDateWidget(**kwargs),
            required = False
        )
    display = CharField(
            label = _('display'),
            required = False,
            widget = TextInput(attrs = {
                    'class': SimpleFormMixin.text_input_classes,
                    'form': 'form'
                })
        )
    inferred = TypedChoiceField(
            choices = ((False, _('based on source')), (True, _('inferred'))),
            coerce = lambda x: x == 'True',
            widget = RadioSelect(attrs = {
                    'class': 'radio',
                    'form': 'form'
                }),
            required = False
        )
    assumed = BooleanField(
            widget = CheckboxInput(attrs = {
                    'class': 'toggle',
                    'form': 'form'
                }),
            required = False
        )

    class Meta:
        model = Event
        fields = [
            'label',
            'event_type',
            'not_before',
            'not_after',
            'display',
            'inferred',
            'assumed',
        ]
        widgets = {
                'label': Select(attrs = {
                        'class': SimpleFormMixin.select_classes,
                        'form': 'form'
                    }),
                'event_type': HiddenInput(attrs = {'form': 'form'}),
            }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.period_id is None and self.period_instance is not None:
            self.instance.period = self.period_instance

    def as_daisy(self):
        form = div(cls='mb-10')
        label_field = self['label']
        with form:
            for field in self.hidden_fields():
                raw(str(field))
            with label(cls=SimpleFormMixin.form_control_classes):
                with div(cls=SimpleFormMixin.label_classes):
                    span(label_field.label, cls=SimpleFormMixin.label_text_classes)
                raw(str(label_field))
            self.get_date_div()
        return mark_safe(str(form))


class EventContributorForm(ModelForm, SimpleFormMixin):
    class Meta:
        model = EventContributor
        fields = ['role']
        widgets = {
                'role': Select(attrs = {
                        'class': SimpleFormMixin.select_classes,
                        'form': 'form'
                    })
            }


    def as_daisy(self):
        form = div(cls='mb-5')
        role_field = self['role']
        with form:
            with label(cls=SimpleFormMixin.form_control_classes):
                with div(cls=SimpleFormMixin.label_classes):
                    span(role_field.label, cls=SimpleFormMixin.label_text_classes)
                raw(str(role_field))
        return mark_safe(str(form))
