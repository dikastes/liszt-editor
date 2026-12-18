from .base import *
from ..models.expression import *
from dominate.tags import div, label, span
from dominate.util import raw
from django.forms import ModelForm, TextInput, Select, HiddenInput, Textarea
from django.db.models.fields import BLANK_CHOICE_DASH
from django import forms
from django.utils.translation import gettext_lazy as _
from django.urls import reverse_lazy
from django.utils.safestring import mark_safe


class ExpressionCreateForm(forms.Form):
    template_manifestation = forms.IntegerField(
        widget=HiddenInput(),
        required=False,
    )

    template_manifestation_search = forms.CharField(
        label=_('template manifestation'),
        required=False,
        widget=TextInput(attrs={
            'class': 'input input-bordered w-full bg-white border-black',
            'placeholder': _('search template manifestation'),
            'hx-get': reverse_lazy('edwoca:template_manifestation_search_view'),
            'hx-trigger': 'keyup changed delay:300ms',
            'hx-target': '#template_manifestation-results'
        })
    )

    def as_daisy(self):
        form = div(cls='mb-10')

        template_manifestation_search_field = self['template_manifestation_search']
        template_manifestation_field = self['template_manifestation']

        with form:
            with label(cls=SimpleFormMixin.form_control_classes):
                with div(cls=SimpleFormMixin.label_classes):
                    span(template_manifestation_search_field.label, cls=SimpleFormMixin.label_text_classes)
                raw(str(template_manifestation_search_field))
                raw(str(template_manifestation_field))
                div(id='template_manifestation-results', cls='w-full bg-base-100 rounded-box shadow-lg')
                if template_manifestation_field.errors:
                    with div(cls=SimpleFormMixin.label_classes):
                        span(template_manifestation_field.errors, cls=SimpleFormMixin.error_label_text_classes)

        return mark_safe(str(form))


class ExpressionRelationsForm(GenericAsDaisyMixin, ModelForm):
    layout = Layouts.LABEL_OUTSIDE

    class Meta:
        model = Expression
        fields = ['private_relations_comment']
        widgets = {
            'private_relations_comment':  Textarea( attrs = {
                'class': SimpleFormMixin.text_area_classes,
                'form': 'form'
            })
        }


class ExpressionForm(ModelForm):
    class Meta:
        model = Expression
        fields = [
            'work_catalog_number',
            'opus_number',
            'condition',
            'private_head_comment'
        ]
        widgets = {
                'work_catalog_number': TextInput( attrs = {
                        'class': SimpleFormMixin.text_input_classes,
                        'form': 'form'
                    }),
                'opus_number': TextInput( attrs = {
                        'class': SimpleFormMixin.text_input_classes,
                        'form': 'form'
                    }),
                'condition': Select( attrs = {
                        'class': SimpleFormMixin.select_classes,
                        'form': 'form'
                    }),
                'private_head_comment': Textarea( attrs = {
                        'class': SimpleFormMixin.text_area_classes,
                        'form': 'form'
                    }),
            }

    def number_as_daisy(self):
        form = div(cls='my-5')

        number_field = self['work_catalog_number']

        with form:
            with label(cls=SimpleFormMixin.form_control_classes):
                with div(cls=SimpleFormMixin.label_classes):
                    span(number_field.label, cls=SimpleFormMixin.label_text_classes)
                raw(str(number_field))

        return mark_safe(str(form))

    def opus_number_as_daisy(self):
        form = div(cls='my-5')

        opus_number_field = self['opus_number']

        with form:
            with label(cls=SimpleFormMixin.form_control_classes):
                with div(cls=SimpleFormMixin.label_classes):
                    span(opus_number_field.label, cls=SimpleFormMixin.label_text_classes)
                raw(str(opus_number_field))

        return mark_safe(str(form))

    def condition_as_daisy(self):
        form = div(cls='my-5')

        condition_field = self['condition']

        with form:
            with label(cls=SimpleFormMixin.form_control_classes):
                with div(cls=SimpleFormMixin.label_classes):
                    span(condition_field.label, cls=SimpleFormMixin.label_text_classes)
                raw(str(condition_field))

        return mark_safe(str(form))

    def comment_as_daisy(self):
        form = div(cls='my-5')

        comment_field = self['private_head_comment']

        with form:
            with label(cls=SimpleFormMixin.form_control_classes):
                with div(cls=SimpleFormMixin.label_classes):
                    span(comment_field.label, cls=SimpleFormMixin.label_text_classes)
                raw(str(comment_field))

        return mark_safe(str(form))


class ExpressionTitleForm(ModelForm):
    class Meta(TitleForm.Meta):
        model = Expression
        fields = [
            'working_title',
            'base_of_standardization',
            'private_title_comment'
        ]
        widgets = {
            'working_title': Textarea( attrs = {
                'class': SimpleFormMixin.text_area_classes,
                'form': 'form'
            }),
            'base_of_standardization': Select( attrs = {
                'class': SimpleFormMixin.select_classes,
                'form': 'form'
            }),
            'private_title_comment': Textarea( attrs = {
                'class': SimpleFormMixin.text_area_classes,
                'form': 'form'
            }),
        }

    def as_daisy(self):
        form = div(cls='my-5')

        working_title_field = self['working_title']
        standardization_field = self['base_of_standardization']

        with form:
            with label(cls=SimpleFormMixin.form_control_classes):
                with div(cls=SimpleFormMixin.label_classes):
                    span(working_title_field.label, cls=SimpleFormMixin.label_text_classes)
                raw(str(working_title_field))
            with label(cls=SimpleFormMixin.form_control_classes):
                with div(cls=SimpleFormMixin.label_classes):
                    span(standardization_field.label, cls=SimpleFormMixin.label_text_classes)
                raw(str(standardization_field))

        return mark_safe(str(form))

    def comment_as_daisy(self):
        form = div(cls='my-5')

        comment_field = self['private_title_comment']

        with form:
            with label(cls=SimpleFormMixin.form_control_classes):
                with div(cls=SimpleFormMixin.label_classes):
                    span(comment_field.label, cls=SimpleFormMixin.label_text_classes)
                raw(str(comment_field))

        return mark_safe(str(form))


class ExpressionHistoryForm(ModelForm, SimpleFormMixin):
    class Meta:
        model = Expression
        fields = ['history', 'private_creation_comment']
        widgets = {
                'history': Textarea( attrs = {
                        'class': SimpleFormMixin.text_area_classes,
                        'form': 'form'
                    }),
                'private_creation_comment': Textarea( attrs = {
                        'class': SimpleFormMixin.text_area_classes,
                        'form': 'form'
                    })
            }


class ExpressionCommentForm(BaseTrackedModelForm, CommentForm):
    class Meta:
        model = Expression
        fields = CommentForm.Meta.fields + BaseTrackedModelForm.Meta.fields
        widgets = dict(
                CommentForm.Meta.widgets,
                **BaseTrackedModelForm.Meta.widgets
            )

    first_save = forms.DateTimeField(
            label=_('first save') + '*',
            required = False,
            disabled = True,
            widget = SelectDateWidget( attrs = { 'class': SimpleFormMixin.select_classes + ' disabled:!bg-white disabled:!border-black disabled:!text-black' })
        )
    last_save = forms.DateTimeField(
            label=_('last save'),
            required = False,
            disabled = True,
            widget = SelectDateWidget( attrs = { 'class': SimpleFormMixin.select_classes + ' disabled:!bg-white disabled:!border-black disabled:!text-black'})
        )

    # this may probably be unified for all commentforms
    def as_daisy(self):
        form = div()

        private_comment_field = self['private_comment']
        public_comment_field = self['public_comment']

        with form:
            with label(cls=SimpleFormMixin.form_control_classes):
                with div(cls=SimpleFormMixin.label_classes):
                    span(private_comment_field.label, cls=SimpleFormMixin.label_text_classes)
                raw(str(private_comment_field))
            with label(cls=SimpleFormMixin.form_control_classes):
                with div(cls=SimpleFormMixin.label_classes):
                    span(public_comment_field.label, cls=SimpleFormMixin.label_text_classes)
                raw(str(public_comment_field))
            self.get_editing_history_div()

        return mark_safe(str(form))


class ExpressionContributorForm(ContributorForm):
    class Meta(ContributorForm.Meta):
        model = ExpressionContributor
        fields = ContributorForm.Meta.fields + [ 'expression' ]
        widgets = dict(ContributorForm.Meta.widgets, **{ 'expression': HiddenInput() })


class RelatedExpressionForm(ModelForm):
    class Meta:
        model = RelatedExpression
        fields = [ 'source_expression', 'target_expression', 'label' ]
        widgets = {
                'source_expression': HiddenInput(),
                'target_expression': HiddenInput(),
                'label': Select( attrs = {
                        'class': 'select w-full select-bordered'
                    })
            }

    def as_daisy(self):
        form = div(cls='mb-10')

        label_container = div(cls='flex-1')
        label_container.add(raw(str(self['label'])))

        form.add(label_container)

        return mark_safe(str(form))


class MovementForm(ModelForm):
    class Meta:
        model = Movement
        fields = [
            'title',
            'subtitle',
            'language',
            'musical_incipit',
            'textual_incipit',
            'metronome_note_value',
            'metronome_time_value',
            #'tempo',
            #'meter'
        ]
        widgets = {
                'title': Textarea( attrs = {
                    'class': SimpleFormMixin.text_area_classes,
                    'form': 'form'
                }),
                'subtitle': Textarea( attrs = {
                    'class': SimpleFormMixin.text_area_classes,
                    'form': 'form'
                }),
                'tempo': TextInput( attrs = {
                    'class': SimpleFormMixin.text_input_classes,
                    'form': 'form'
                }),
                'musical_incipit': Textarea( attrs = {
                    'class': SimpleFormMixin.text_area_classes,
                    'form': 'form'
                }),
                'textual_incipit': Textarea( attrs = {
                    'class': SimpleFormMixin.text_area_classes,
                    'form': 'form'
                }),
                'language': Select( attrs = {
                    'class': SimpleFormMixin.select_classes,
                    'form': 'form'
                }),
                'metronome_note_value': Select( attrs = {
                    'class': SimpleFormMixin.select_classes,
                    'form': 'form'
                }),
                'metronome_time_value': TextInput( attrs = {
                    'class': SimpleFormMixin.text_input_classes,
                    'form': 'form'
                }),
            }

    note = forms.ChoiceField(
        label = Key._meta.get_field('note').verbose_name,
        choices = BLANK_CHOICE_DASH + Key.Note.choices,
        required = False,
        widget = Select(
            attrs = {
                'class': SimpleFormMixin.select_classes,
                'form': 'form'
            }
        )
    )
    accidental = forms.ChoiceField(
        label = Key._meta.get_field('accidental').verbose_name,
        choices = BLANK_CHOICE_DASH + Key.Acc.choices,
        required = False,
        widget = Select(
            attrs = {
                'class': SimpleFormMixin.select_classes,
                'form': 'form'
            }
        )
    )
    mode = forms.ChoiceField(
        label = Key._meta.get_field('mode').verbose_name,
        choices = BLANK_CHOICE_DASH + Key.Mode.choices,
        required = False,
        widget = Select(
            attrs = {
                'class': SimpleFormMixin.select_classes,
                'form': 'form'
            }
        )
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            self.fields['mode'].initial = self.instance.key.mode
            self.fields['note'].initial = self.instance.key.note
            self.fields['accidental'].initial = self.instance.key.accidental

    def save(self, commit=True):
        instance = super().save(commit = commit)

        key = instance.key
        key.mode = self.cleaned_data['mode']
        key.note = self.cleaned_data['note']
        key.accidental = self.cleaned_data['accidental']

        if commit:
            key.save()

        return instance

    def as_daisy(self):
        form = div()

        title_field = self['title']
        subtitle_field = self['subtitle']
        language_field = self['language']
        musical_incipit_field = self['musical_incipit']
        textual_incipit_field = self['textual_incipit']
        metronome_note_value_field = self['metronome_note_value']
        metronome_time_value_field = self['metronome_time_value']
        mode_field = self['mode']
        note_field = self['note']
        accidental_field = self['accidental']

        with form:
            with label(cls=SimpleFormMixin.form_control_classes):
                with div(cls=SimpleFormMixin.label_classes):
                    span(title_field.label, cls=SimpleFormMixin.label_text_classes)
                raw(str(title_field))
            with label(cls=SimpleFormMixin.form_control_classes):
                with div(cls=SimpleFormMixin.label_classes):
                    span(subtitle_field.label, cls=SimpleFormMixin.label_text_classes)
                raw(str(subtitle_field))
            with label(cls=SimpleFormMixin.form_control_classes):
                with div(cls=SimpleFormMixin.label_classes):
                    span(language_field.label, cls=SimpleFormMixin.label_text_classes)
                raw(str(language_field))
            with label(cls=SimpleFormMixin.form_control_classes):
                with div(cls=SimpleFormMixin.label_classes):
                    span(musical_incipit_field.label, cls=SimpleFormMixin.label_text_classes)
                raw(str(musical_incipit_field))
            with div(cls=SimpleFormMixin.palette_classes):
                with label(cls=SimpleFormMixin.palette_form_control_classes):
                    with div(cls=SimpleFormMixin.label_classes):
                        span(metronome_note_value_field.label, cls=SimpleFormMixin.label_text_classes)
                    raw(str(metronome_note_value_field))
                with label(cls=SimpleFormMixin.palette_form_control_classes):
                    with div(cls=SimpleFormMixin.label_classes):
                        span(metronome_time_value_field.label, cls=SimpleFormMixin.label_text_classes)
                    raw(str(metronome_time_value_field))
            with div(cls=SimpleFormMixin.palette_classes):
                with label(cls=SimpleFormMixin.palette_form_control_classes):
                    with div(cls=SimpleFormMixin.label_classes):
                        span(note_field.label, cls=SimpleFormMixin.label_text_classes)
                    raw(str(note_field))
                with label(cls=SimpleFormMixin.palette_form_control_classes):
                    with div(cls=SimpleFormMixin.label_classes):
                        span(accidental_field.label, cls=SimpleFormMixin.label_text_classes)
                    raw(str(accidental_field))
                with label(cls=SimpleFormMixin.palette_form_control_classes):
                    with div(cls=SimpleFormMixin.label_classes):
                        span(mode_field.label, cls=SimpleFormMixin.label_text_classes)
                    raw(str(mode_field))
            with label(cls=SimpleFormMixin.form_control_classes):
                with div(cls=SimpleFormMixin.label_classes):
                    span(textual_incipit_field.label, cls=SimpleFormMixin.label_text_classes)
                raw(str(textual_incipit_field))

        return mark_safe(str(form))


class MeterForm(ModelForm):
    class Meta:
        model = Meter
        fields = [
            'numerator',
            'denominator',
            'symbol'
        ]
        widgets = {
                'numerator': forms.NumberInput( attrs = {
                    'class': SimpleFormMixin.text_input_classes,
                    'form': 'form',
                    'min': 0
                }),
                'denominator': forms.NumberInput( attrs = {
                    'class': SimpleFormMixin.text_input_classes,
                    'form': 'form',
                    'min': 0
                }),
                'symbol': HiddenInput( attrs = {
                    'form': 'form'
                })
            }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk and self.instance.symbol:
            self.fields['numerator'].widget.attrs['disabled'] = True
            self.fields['denominator'].widget.attrs['disabled'] = True

    def clean_numerator(self):
        return self.cleaned_data.get('numerator') or 0

    def clean_denominator(self):
        return self.cleaned_data.get('denominator') or 0


class KeyForm(ModelForm):
    class Meta:
        model = Key
        fields = [ 'note', 'accidental', 'mode' ]
        widgets = {
                'note': Select( attrs = {
                        'class': 'select w-full select-bordered'
                    }),
                'accidental': Select( attrs = {
                        'class': 'select w-full select-bordered'
                    }),
                'mode': Select( attrs = {
                        'class': 'select w-full select-bordered'
                    })
            }


class IndexNumberForm(ModelForm):
    def as_daisy(self):
        form = div()
        form.add(raw(str(self['expression'])))
        form.add(raw(str(self['index'])))
        number_label = label(self['number'].label, _for=self['number'].id_for_label, cls='input input-bordered flex items-center gap-2 my-5')
        number_label.add(raw(str(self['number'])))
        form.add(number_label)
        return mark_safe(str(form))

    class Meta:
        model = IndexNumber
        fields = ['expression', 'index', 'number']
        widgets = {
                'index': Select( attrs = {
                        'class': 'select w-full select-bordered'
                    }),
                'number': TextInput( attrs = {
                        'class': 'grow w-full'
                    }),
                'id': HiddenInput(),
                'expression': HiddenInput(),
            }


class ExpressionForeignCatalogNumberForm(BaseForeingCatalogNumberForm):
    class Meta:
        model = ExpressionForeignCatalogNumber
        fields = BaseForeingCatalogNumberForm.Meta.fields
        widgets = BaseForeingCatalogNumberForm.Meta.widgets


class ExpressionReferenceCommentForm(GenericAsDaisyMixin, ModelForm):
    layout = Layouts.LABEL_OUTSIDE

    class Meta:
        model = Expression
        fields = ['private_reference_comment']
        widgets = {
            'private_reference_comment': Textarea(attrs={
                'class': SimpleFormMixin.text_area_classes,
                'form': 'form'
            })
        }


class ExpressionReferenceWorkForm(GenericAsDaisyMixin, ModelForm):
    layout = Layouts.LABEL_OUTSIDE

    class Meta:
        model = ExpressionReferenceWork
        fields = ['reference_type']
        widgets = {
            'reference_type': Select(attrs={
                'class': SimpleFormMixin.select_classes,
                'form': 'form'
            })
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        reference_work = self.instance.reference_work if self.instance else None
        is_music = (
            reference_work is not None
            and reference_work.category == 'music'
        )
        if not is_music:
            inspired = BaseReferenceWork.ReferenceType.INSPIRED
            self.fields['reference_type'].disabled = True
            self.fields['reference_type'].initial = inspired
            self.initial['reference_type'] = inspired
