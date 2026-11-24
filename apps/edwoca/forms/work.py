from .base import *
from ..models.work import *
from dominate.tags import div, label, span
from dominate.util import raw
from django import forms
from django.utils.translation import gettext_lazy as _
from liszt_util.forms.forms import GenericAsDaisyMixin
from django.forms import ModelForm, TextInput, Select, HiddenInput, CheckboxInput, Textarea
from django.forms.models import inlineformset_factory, formset_factory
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
            'gnd_id': Textarea( attrs = {
                    'class': SimpleFormMixin.text_input_classes,
                    'form': 'form'
                }),
            'private_head_comment': Textarea( attrs = {
                    'class': SimpleFormMixin.text_input_classes,
                    'form': 'form'
                }),
        }


class WorkTitleForm(TitleForm):
    class Meta(TitleForm.Meta):
        model = WorkTitle
        fields = TitleForm.Meta.fields + ['work']
        widgets = dict(TitleForm.Meta.widgets, **{ 'work': HiddenInput() })


class WorkHistoryForm(ModelForm, SimpleFormMixin):
    class Meta:
        model = Work
        fields = ['history']
        widgets = {
                'history': Textarea( attrs = {
                        'class': SimpleFormMixin.text_area_classes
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
        fields = ContributorForm.Meta.fields + ['work']
        widgets = dict(ContributorForm.Meta.widgets, **{ 'work': HiddenInput() })


class WorkBibForm(BaseBibForm):
    class Meta(BaseBibForm.Meta):
        model = WorkBib
        fields = BaseBibForm.Meta.fields + [ 'work' ]
        widgets = dict(BaseBibForm.Meta.widgets, **{ 'work': HiddenInput() })


class RelatedWorkForm(ModelForm):
    class Meta:
        model = RelatedWork
        fields = [ 'source_work', 'target_work', 'label' ]
        widgets = {
                'source_work': HiddenInput(),
                'target_work': HiddenInput(),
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


WorkTitleFormSet = inlineformset_factory(
        Work,
        WorkTitle,
        form = WorkTitleForm,
        formset = SkipEmptyTitleFormSet,
        extra = 1,
        max_num = 100,
        can_delete = True
    )

class WorkCreateForm(GenericAsDaisyMixin, forms.Form):
    temporary_title = forms.CharField(label='Temporärer Titel', max_length=255, required=True, widget=TextInput(attrs={'class': 'input input-bordered w-full'}))
