from .base import *
from ..models.work import *
from dominate.tags import div, label, span
from dominate.util import raw
from django import forms
from django.utils.translation import gettext_lazy as _
from liszt_util.forms.forms import GenericAsDaisyMixin
from django.forms import ModelForm, TextInput, Select, HiddenInput, Textarea
from django.utils.safestring import mark_safe


class WorkRelationsForm(GenericAsDaisyMixin, ModelForm):
    layout = Layouts.LABEL_OUTSIDE

    class Meta:
        model = Work
        fields = ['private_relations_comment']
        widgets = {
            'private_relations_comment':  Textarea( attrs = {
                'class': SimpleFormMixin.text_area_classes,
                'form': 'form'
            })
        }


class WorkForm(GenericAsDaisyMixin, ModelForm):
    layout = Layouts.LABEL_OUTSIDE

    class Meta:
        model = Work
        fields = [
            'work_catalog_number',
            'gnd_id',
            'private_head_comment'
        ]
        widgets = {
            'work_catalog_number': TextInput( attrs = {
                    'class': SimpleFormMixin.text_input_classes,
                    'form': 'form'
                }),
            'gnd_id': TextInput( attrs = {
                    'class': SimpleFormMixin.text_input_classes,
                    'form': 'form'
                }),
            'private_head_comment': Textarea( attrs = {
                    'class': SimpleFormMixin.text_area_classes,
                    'form': 'form'
                }),
        }

    def catalog_number_as_daisy(self):
        form = div(cls='my-5')

        number_field = self['work_catalog_number']

        with form:
            with label(cls=SimpleFormMixin.form_control_classes):
                with div(cls=SimpleFormMixin.label_classes):
                    span(number_field.label, cls=SimpleFormMixin.label_text_classes)
                raw(str(number_field))

        return mark_safe(str(form))

    def gnd_id_as_daisy(self):
        form = div(cls='my-5')

        id_field = self['gnd_id']

        with form:
            with label(cls=SimpleFormMixin.form_control_classes):
                with div(cls=SimpleFormMixin.label_classes):
                    span(id_field.label, cls=SimpleFormMixin.label_text_classes)
                raw(str(id_field))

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


class WorkTitleForm(ModelForm):
    class Meta(TitleForm.Meta):
        model = Work
        fields = [
            'working_title',
            'base_of_standardization',
            'preferred_title',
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
            'preferred_title': Textarea( attrs = {
                'class': SimpleFormMixin.text_area_classes,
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
        preferred_title_field = self['preferred_title']

        with form:
            with label(cls=SimpleFormMixin.form_control_classes):
                with div(cls=SimpleFormMixin.label_classes):
                    span(working_title_field.label, cls=SimpleFormMixin.label_text_classes)
                raw(str(working_title_field))
            with label(cls=SimpleFormMixin.form_control_classes):
                with div(cls=SimpleFormMixin.label_classes):
                    span(standardization_field.label, cls=SimpleFormMixin.label_text_classes)
                raw(str(standardization_field))
            with label(cls=SimpleFormMixin.form_control_classes):
                with div(cls=SimpleFormMixin.label_classes):
                    span(preferred_title_field.label, cls=SimpleFormMixin.label_text_classes)
                raw(str(preferred_title_field))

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


class WorkHistoryForm(ModelForm, SimpleFormMixin):
    class Meta:
        model = Work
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


class WorkCommentForm(BaseTrackedModelForm, CommentForm):
    class Meta:
        model = Work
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


class WorkHeadCommentForm(ModelForm, SimpleFormMixin):
    class Meta:
        model = Work
        fields = ['private_head_comment']
        widgets = {
                'private_head_comment': Textarea( attrs = {
                        'class': SimpleFormMixin.text_area_classes
                    })
            }




class WorkContributorForm(ContributorForm):
    class Meta(ContributorForm.Meta):
        model = WorkContributor
        fields = ['person', 'corporation', 'role', 'id', 'work']
        widgets = dict(
            ContributorForm.Meta.widgets,
            **{
                'corporation': HiddenInput(),
                'work': HiddenInput()
            }
        )

    def clean(self):
        cleaned_data = super().clean()
        person = cleaned_data.get('person')
        corporation = cleaned_data.get('corporation')
        if bool(person) == bool(corporation):
            raise forms.ValidationError(
                _('a contributor must be either a person or a corporation')
            )
        return cleaned_data


class WorkBibForm(BaseBibForm):
    class Meta(BaseBibForm.Meta):
        model = WorkBib
        fields = BaseBibForm.Meta.fields + [ 'work' ]
        widgets = dict(BaseBibForm.Meta.widgets, **{ 'work': HiddenInput() })


class WorkCreateForm(GenericAsDaisyMixin, forms.Form):
    temporary_title = forms.CharField(label='Temporärer Titel', max_length=255, required=True, widget=TextInput(attrs={'class': 'input w-full bg-white border-none'}))


class WorkForeignCatalogNumberForm(BaseForeingCatalogNumberForm):
    class Meta:
        model = WorkForeignCatalogNumber
        fields = BaseForeingCatalogNumberForm.Meta.fields
        widgets = BaseForeingCatalogNumberForm.Meta.widgets


class AlternativeWorkTitleForm(GenericAsDaisyMixin, ModelForm):
    layout = Layouts.LABEL_OUTSIDE

    class Meta:
        model = AlternativeWorkTitle
        fields = [
            'title',
            'title_type'
        ]
        widgets = {
            'title': TextInput(attrs = {
                'class': SimpleFormMixin.text_input_classes,
                'form': 'form'
            }),
            'title_type': Select(attrs = {
                'class': SimpleFormMixin.select_classes,
                'form': 'form'
            })
        }

    def as_daisy(self):
        form = div(cls=SimpleFormMixin.palette_classes + ' my-5')

        title_field = self['title']
        type_field = self['title_type']

        with form:
            with label(cls=SimpleFormMixin.palette_form_control_classes):
                with div(cls=SimpleFormMixin.label_classes):
                    span(title_field.label, cls=SimpleFormMixin.label_text_classes)
                raw(str(title_field))
            with label(cls=SimpleFormMixin.palette_form_control_classes):
                with div(cls=SimpleFormMixin.label_classes):
                    span(type_field.label, cls=SimpleFormMixin.label_text_classes)
                raw(str(type_field))

        return mark_safe(str(form))


class WorkReferenceCommentForm(GenericAsDaisyMixin, ModelForm):
    layout = Layouts.LABEL_OUTSIDE

    class Meta:
        model = Work
        fields = [ 'private_reference_comment' ]
        widgets = {
            'private_reference_comment': Textarea( attrs = {
                'class': SimpleFormMixin.text_area_classes,
                'form': 'form'
            })
        }


class ReferenceWorkForm(GenericAsDaisyMixin, ModelForm):
    layout = Layouts.LABEL_OUTSIDE

    class Meta:
        model = ReferenceWork
        fields = [ 'reference_type' ]
        widgets = {
            'reference_type': Select( attrs = {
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
