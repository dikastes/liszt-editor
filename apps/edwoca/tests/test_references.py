from django.test import TestCase
from django.urls import reverse
from dmad_on_django.models import Corporation, Person, Place, SubjectTerm, SubjectTermName, Work as DmadWork
from ..models import (
    Work,
    Expression,
    ReferenceWork,
    ExpressionReferenceWork,
    ExpressionReferencePerson,
    ExpressionReferenceCorporation,
    ExpressionReferencePlace,
    ExpressionReferenceSubjectTerm,
)


class WorkReferencesTest(TestCase):

    def setUp(self):
        self.work = Work.objects.create()
        self.dmad_work = DmadWork.objects.create(interim_designator='Dmad Work', category=DmadWork.Category.MUSIC)

    def test_references_page_add_save_and_remove(self):
        url = reverse('edwoca:work_references', kwargs={'pk': self.work.pk})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'reference_works')

        add_response = self.client.post(
            reverse('edwoca:htmx_update'),
            {
                'app': 'edwoca',
                'model_name': 'work',
                'target_app': 'dmad',
                'target_model': 'work',
                'model_id': self.work.pk,
                'target_model_id': self.dmad_work.pk,
                'field_name': 'reference_works',
                'label': 'reference work',
                'multiplicity': 'multiple',
            },
        )
        self.assertEqual(add_response.status_code, 200)
        relation = ReferenceWork.objects.get(work=self.work)
        self.assertEqual(relation.reference_work, self.dmad_work)
        response = self.client.get(url)
        self.assertContains(
            response,
            'pseudo-input flex items-center border border-black',
        )

        save_response = self.client.post(
            url,
            {
                'private_reference_comment': 'Reference note',
                f'reference-work-{relation.pk}-reference_type': 'RV',
            },
        )
        self.assertRedirects(save_response, url)
        relation.refresh_from_db()
        self.work.refresh_from_db()
        self.assertEqual(relation.reference_type, 'RV')
        self.assertEqual(self.work.private_reference_comment, 'Reference note')

        remove_response = self.client.post(
            url,
            {'delete-reference-work': relation.pk},
        )
        self.assertRedirects(remove_response, url)
        self.assertFalse(ReferenceWork.objects.filter(pk=relation.pk).exists())

    def test_non_music_reference_type_is_fixed_to_inspired(self):
        dmad_work = DmadWork.objects.create(
            interim_designator='Novel',
            category=DmadWork.Category.LITERATURE,
        )
        relation = ReferenceWork.objects.create(
            work=self.work,
            reference_work=dmad_work,
            reference_type='FA',
        )
        url = reverse('edwoca:work_references', kwargs={'pk': self.work.pk})

        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        form = response.context['reference_work_forms'][0]
        self.assertTrue(form.fields['reference_type'].disabled)
        self.assertContains(response, 'disabled')

        response = self.client.post(
            url,
            {
                'private_reference_comment': '',
                f'reference-work-{relation.pk}-reference_type': 'FA',
            },
        )
        self.assertRedirects(response, url)
        relation.refresh_from_db()
        self.assertEqual(relation.reference_type, 'IN')


class ExpressionReferencesTest(TestCase):

    def setUp(self):
        self.expression = Expression.objects.create(
            incipit_music='',
            incipit_text='',
            period_comment='',
            history='',
        )
        self.corporation = Corporation.objects.create(interim_designator='Corp')
        self.person = Person.objects.create(interim_designator='Person')
        self.place = Place.objects.create(interim_designator='Place')
        self.subject_term = SubjectTerm.objects.create(interim_designator='Term')
        SubjectTermName.objects.create(
            subject_term=self.subject_term, name='Term',
        )
        self.dmad_work = DmadWork.objects.create(interim_designator='Dmad Work', category=DmadWork.Category.MUSIC)

    def test_references_page_and_menu_link(self):
        response = self.client.get(reverse(
            'edwoca:expression_references',
            kwargs={'pk': self.expression.pk},
        ))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'private_reference_comment')

        detail_response = self.client.get(reverse(
            'edwoca:expression_detail',
            kwargs={'pk': self.expression.pk},
        ))
        self.assertEqual(detail_response.status_code, 200)
        self.assertContains(
            detail_response,
            reverse(
                'edwoca:expression_references',
                kwargs={'pk': self.expression.pk},
            ),
        )

    def test_add_references_via_htmx(self):
        targets = [
            ('dmad', 'work', self.dmad_work, 'reference_works'),
            ('dmad', 'person', self.person, 'reference_persons'),
            ('dmad', 'corporation', self.corporation, 'reference_corporations'),
            ('dmad', 'place', self.place, 'reference_places'),
            ('dmad', 'subjectterm', self.subject_term, 'reference_subject_terms'),
        ]

        for target_app, target_model, target, field_name in targets:
            with self.subTest(field_name=field_name):
                response = self.client.post(
                    reverse('edwoca:htmx_update'),
                    {
                        'app': 'edwoca',
                        'model_name': 'expression',
                        'target_app': target_app,
                        'target_model': target_model,
                        'model_id': self.expression.pk,
                        'target_model_id': target.pk,
                        'field_name': field_name,
                        'label': field_name,
                        'multiplicity': 'multiple',
                    },
                )
                self.assertEqual(response.status_code, 200)
                self.assertTrue(
                    getattr(self.expression, field_name).filter(pk=target.pk).exists()
                )

    def test_save_reference_type_and_comment(self):
        relation = ExpressionReferenceWork.objects.create(
            expression=self.expression,
            reference_work=self.dmad_work,
        )

        response = self.client.post(
            reverse('edwoca:expression_references', kwargs={'pk': self.expression.pk}),
            {
                'private_reference_comment': 'Reference note',
                f'reference-work-{relation.pk}-reference_type': 'FA',
            },
        )

        self.assertRedirects(
            response,
            reverse('edwoca:expression_references', kwargs={'pk': self.expression.pk}),
        )
        relation.refresh_from_db()
        self.expression.refresh_from_db()
        self.assertEqual(relation.reference_type, 'FA')
        self.assertEqual(self.expression.private_reference_comment, 'Reference note')

    def test_non_music_reference_type_is_fixed_to_inspired(self):
        dmad_work = DmadWork.objects.create(
            interim_designator='Painting',
            category=DmadWork.Category.VISUAL_ARTS,
        )
        relation = ExpressionReferenceWork.objects.create(
            expression=self.expression,
            reference_work=dmad_work,
            reference_type='FA',
        )
        url = reverse(
            'edwoca:expression_references',
            kwargs={'pk': self.expression.pk},
        )

        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        form = response.context['reference_work_forms'][0]
        self.assertTrue(form.fields['reference_type'].disabled)

        response = self.client.post(
            url,
            {
                'private_reference_comment': '',
                f'reference-work-{relation.pk}-reference_type': 'FA',
            },
        )
        self.assertRedirects(response, url)
        relation.refresh_from_db()
        self.assertEqual(relation.reference_type, 'IN')

    def test_remove_references(self):
        associations = [
            (
                ExpressionReferenceWork,
                'work',
                'reference_work',
                self.dmad_work,
            ),
            (
                ExpressionReferencePerson,
                'person',
                'reference_person',
                self.person,
            ),
            (
                ExpressionReferenceCorporation,
                'corporation',
                'reference_corporation',
                self.corporation,
            ),
            (
                ExpressionReferencePlace,
                'place',
                'reference_place',
                self.place,
            ),
            (
                ExpressionReferenceSubjectTerm,
                'subject_term',
                'reference_subject_term',
                self.subject_term,
            ),
        ]

        for relation_model, category, field, target in associations:
            with self.subTest(category=category):
                relation = relation_model.objects.create(
                    expression=self.expression,
                    **{field: target}
                )
                delete_string = f'delete-reference-{category.replace("_", "-")}'
                response = self.client.post(
                    reverse(
                        'edwoca:expression_references',
                        kwargs={'pk': self.expression.pk},
                    ),
                    {delete_string: relation.pk},
                )
                self.assertRedirects(
                    response,
                    reverse(
                        'edwoca:expression_references',
                        kwargs={'pk': self.expression.pk},
                    ),
                )
                self.assertFalse(relation_model.objects.filter(pk=relation.pk).exists())
