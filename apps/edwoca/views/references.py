from django.shortcuts import get_object_or_404, redirect, render

from ..models.work import (
    ReferenceWork,
    ReferencePerson,
    ReferenceCorporation,
    ReferencePlace,
    ReferenceSubjectTerm,
)
from ..models.expression import (
    ExpressionReferenceWork,
    ExpressionReferencePerson,
    ExpressionReferenceCorporation,
    ExpressionReferencePlace,
    ExpressionReferenceSubjectTerm,
)


WORK_REFERENCE_MODELS = {
    'work': ReferenceWork,
    'person': ReferencePerson,
    'corporation': ReferenceCorporation,
    'place': ReferencePlace,
    'subject_term': ReferenceSubjectTerm,
}

EXPRESSION_REFERENCE_MODELS = {
    'work': ExpressionReferenceWork,
    'person': ExpressionReferencePerson,
    'corporation': ExpressionReferenceCorporation,
    'place': ExpressionReferencePlace,
    'subject_term': ExpressionReferenceSubjectTerm,
}


def handle_references(
    request,
    obj,
    *,
    template,
    entity_type,
    url_name,
    reference_work_form_class,
    comment_form_class,
    relation_models
):
    context = {
        'object': obj,
        'entity_type': entity_type,
    }

    delete_strings = {
        category: f'delete-reference-{category.replace("_", "-")}'
        for category in relation_models
    }
    for category, delete_string in delete_strings.items():
        context[f'delete_reference_{category}_string'] = delete_string

    def build_reference_work_forms(data=None):
        forms = []
        for relation in obj.reference_work_relations.all():
            prefix = f'reference-work-{relation.pk}'
            form_kwargs = {
                'instance': relation,
                'prefix': prefix,
            }
            if data is not None:
                form_kwargs['data'] = data
            forms.append(reference_work_form_class(**form_kwargs))
        return forms

    if request.method == 'POST':
        for category, delete_string in delete_strings.items():
            if delete_string in request.POST:
                relation_model = relation_models[category]
                relation = get_object_or_404(
                    relation_model,
                    pk=request.POST.get(delete_string),
                    **{entity_type: obj}
                )
                relation.delete()
                return redirect(url_name, pk=obj.pk)

        reference_work_forms = build_reference_work_forms(request.POST)
        form = comment_form_class(request.POST, instance=obj)
        all_forms = reference_work_forms + [form]

        if all(f.is_valid() for f in all_forms):
            for f in all_forms:
                f.save()
            return redirect(url_name, pk=obj.pk)

        context.update({
            'form': form,
            'reference_work_forms': reference_work_forms
        })
        return render(request, template, context)

    reference_work_forms = build_reference_work_forms()
    form = comment_form_class(instance=obj)
    context.update({
        'form': form,
        'reference_work_forms': reference_work_forms
    })
    return render(request, template, context)
