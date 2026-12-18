from unittest.mock import patch

from django.test import TestCase
from django.urls import reverse
from dmad_on_django.models import Corporation, Period
from dmrism.models import ItemSignature, Publication, RelatedExpression

from dmont.models import Genre
from ..models import (
    Expression,
    Letter,
    Manifestation,
    Work,
    WorkForeignCatalogNumber,
    WorkTitle,
)


class ManifestationCreationWorkflowTest(TestCase):

    def setUp(self):
        self.publisher = Corporation.objects.create(interim_designator='Publisher')

    def test_print_creation_creates_related_objects(self):
        response = self.client.post(
            reverse('edwoca:manifestation_create'),
            {
                'source_title': 'Print title',
                'working_title': 'Working title',
                'publisher': self.publisher.pk,
                'plate_number': '123',
            },
        )

        self.assertEqual(response.status_code, 302)
        manifestation = Manifestation.objects.get(source_title='Print title')
        self.assertEqual(manifestation.source_type, Manifestation.SourceType.PRINT)
        self.assertEqual(manifestation.plate_number, '123')
        self.assertEqual(
            manifestation.expression_relations.get().working_title,
            'Working title',
        )
        self.assertEqual(
            manifestation.publications.get().publisher,
            self.publisher,
        )

    def test_invalid_print_form_creates_nothing_and_renders_form(self):
        response = self.client.post(
            reverse('edwoca:manifestation_create'),
            {
                'publisher': 'not-an-integer',
                'working_title': 'Should not be saved',
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Manifestation.objects.count(), 0)
        self.assertEqual(RelatedExpression.objects.count(), 0)
        self.assertEqual(Publication.objects.count(), 0)
        self.assertEqual(Period.objects.count(), 0)

    def test_print_creation_rolls_back_when_publisher_creation_fails(self):
        with patch(
            'edwoca.views.manifestation.create.Publication.objects.create',
            side_effect=RuntimeError('publication failed'),
        ):
            with self.assertRaises(RuntimeError):
                self.client.post(
                    reverse('edwoca:manifestation_create'),
                    {
                        'source_title': 'Print title',
                        'working_title': 'Working title',
                        'publisher': self.publisher.pk,
                    },
                )

        self.assertEqual(Manifestation.objects.count(), 0)
        self.assertEqual(RelatedExpression.objects.count(), 0)
        self.assertEqual(Publication.objects.count(), 0)
        self.assertEqual(Period.objects.count(), 0)

    def test_invalid_singleton_form_creates_nothing(self):
        response = self.client.post(
            reverse('edwoca:singleton_create'),
            {
                'library': 'not-an-integer',
                'signature': 'A 1',
                'working_title': 'Should not be saved',
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Manifestation.objects.count(), 0)
        self.assertEqual(ItemSignature.objects.count(), 0)
        self.assertEqual(RelatedExpression.objects.count(), 0)

    def test_singleton_creation_rolls_back_when_item_creation_fails(self):
        from dmrism.models import Library

        library = Library.objects.create(siglum='D-TEST', name='Test Library')
        with patch(
            'edwoca.views.manifestation.create.Item.objects.create',
            side_effect=RuntimeError('item failed'),
        ):
            with self.assertRaises(RuntimeError):
                self.client.post(
                    reverse('edwoca:singleton_create'),
                    {
                        'library': library.pk,
                        'signature': 'A 1',
                        'working_title': 'Working title',
                    },
                )

        self.assertEqual(Manifestation.objects.count(), 0)
        self.assertEqual(ItemSignature.objects.count(), 0)
        self.assertEqual(RelatedExpression.objects.count(), 0)


class WorkWorkflowTest(TestCase):

    def test_work_create_with_temporary_title(self):
        response = self.client.post(
            reverse('edwoca:work_create'),
            {'temporary_title': 'Temporary work'},
        )

        work = Work.objects.get()
        self.assertRedirects(response, reverse('edwoca:work_update', kwargs={'pk': work.pk}))
        self.assertEqual(work.titles.get().title, 'Temporary work')

    def test_work_create_without_title_creates_nothing(self):
        response = self.client.post(reverse('edwoca:work_create'), {})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Work.objects.count(), 0)
        self.assertEqual(WorkTitle.objects.count(), 0)

    def test_work_create_form_has_label_outside_and_borderless_field(self):
        response = self.client.get(reverse('edwoca:work_create'))

        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        self.assertIn('<span class="label-text">Temporärer Titel</span>', html)
        self.assertIn(
            'class="input w-full bg-white border-none"',
            html,
        )
        self.assertNotIn('input-bordered', html)
        self.assertNotIn('border-base-300', html)

    def update_work(self, work, **extra_data):
        data = {
            'work_catalog_number': '',
            'gnd_id': '',
            'private_head_comment': '',
        }
        data.update(extra_data)
        return self.client.post(
            reverse('edwoca:work_update', kwargs={'pk': work.pk}),
            data,
        )

    def test_work_update_add_expression_redirects_to_create_step_and_delete(self):
        work = Work.objects.create()
        create_url = reverse('edwoca:expression_create', kwargs={'pk': work.pk})

        response = self.update_work(work, **{'add-expression': ''})
        self.assertRedirects(response, create_url)
        self.assertFalse(Expression.objects.filter(work=work).exists())

        response = self.client.post(create_url, {})
        self.assertRedirects(
            response,
            reverse('edwoca:work_relations', kwargs={'pk': work.pk}),
        )
        expression = Expression.objects.get(work=work)

        response = self.update_work(
            work,
            **{'delete-expression': str(expression.pk)},
        )
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Expression.objects.filter(pk=expression.pk).exists())

    def test_expression_create_copies_head_comment_from_template_manifestation(self):
        work = Work.objects.create()
        template_manifestation = Manifestation.objects.create(
            source_title='Vorlagendruck',
            private_head_comment='Kommentar der Vorlage',
        )
        create_url = reverse('edwoca:expression_create', kwargs={'pk': work.pk})

        page = self.client.get(create_url)
        self.assertContains(page, 'name="template_manifestation_search"')
        self.assertContains(page, 'name="template_manifestation"')

        search_response = self.client.get(
            reverse('edwoca:template_manifestation_search_view'),
            {'template_manifestation_search': 'Vorlagendruck'},
        )
        self.assertEqual(search_response.status_code, 200)
        self.assertContains(search_response, 'Vorlagendruck')
        self.assertContains(
            search_response,
            f"selectResult('{template_manifestation.pk}'",
        )

        response = self.client.post(
            create_url,
            {'template_manifestation': template_manifestation.pk},
        )
        self.assertRedirects(
            response,
            reverse('edwoca:work_relations', kwargs={'pk': work.pk}),
        )
        expression = Expression.objects.get(work=work)
        self.assertEqual(
            expression.private_head_comment,
            template_manifestation.private_head_comment,
        )
        self.assertTrue(
            expression.manifestations.filter(pk=template_manifestation.pk).exists()
        )

    def test_expression_create_with_invalid_template_creates_nothing(self):
        work = Work.objects.create()
        create_url = reverse('edwoca:expression_create', kwargs={'pk': work.pk})

        response = self.client.post(create_url, {'template_manifestation': 9999})

        self.assertEqual(response.status_code, 404)
        self.assertFalse(Expression.objects.filter(work=work).exists())

    def test_work_update_can_add_and_remove_foreign_catalog_number(self):
        work = Work.objects.create()

        self.update_work(work, **{'add-foreign-catalog-number': ''})
        catalog_number = WorkForeignCatalogNumber.objects.get(work=work)

        prefix = f'foreign-catalog-number-{catalog_number.pk}'
        response = self.update_work(
            work,
            **{
                'remove-foreign-catalog-number': str(catalog_number.pk),
                f'{prefix}-catalog': catalog_number.catalog,
                f'{prefix}-number': catalog_number.number or '',
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertFalse(
            WorkForeignCatalogNumber.objects.filter(pk=catalog_number.pk).exists()
        )

    def test_work_update_has_genre_search_and_supports_genres(self):
        work = Work.objects.create()
        genre = Genre.objects.create(genre_name='Sinfonie')

        response = self.client.get(
            reverse('edwoca:work_update', kwargs={'pk': work.pk})
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'LQWV-Nummer')
        self.assertContains(response, 'GND-Nummer')
        self.assertContains(response, 'Gattung')
        self.assertContains(response, f'id="search-container-work-{work.pk}-genres"')
        self.assertContains(response, '"target_model": "genre"')
        self.assertContains(response, '"field_name": "genres"')

        response = self.client.post(
            reverse('edwoca:htmx_update'),
            {
                'app': 'edwoca',
                'model_name': 'work',
                'target_app': 'dmont',
                'target_model': 'genre',
                'model_id': work.pk,
                'target_model_id': genre.pk,
                'field_name': 'genres',
                'label': 'genre',
                'multiplicity': 'multiple',
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(work, genre.works.all())

        self.update_work(work, **{'remove-genre': str(genre.pk)})
        self.assertNotIn(work, genre.works.all())

    def test_work_update_has_expression_search_and_links_existing_expression(self):
        work = Work.objects.create()
        expression = Expression.objects.create()

        response = self.client.get(
            reverse('edwoca:work_update', kwargs={'pk': work.pk})
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            f'id="search-container-work-{work.pk}-expressions"',
        )
        self.assertContains(response, '"target_model": "expression"')
        self.assertContains(response, '"field_name": "expressions"')
        self.assertContains(response, 'Fassungen durchsuchen')

        response = self.client.post(
            reverse('edwoca:htmx_update'),
            {
                'app': 'edwoca',
                'model_name': 'work',
                'target_app': 'edwoca',
                'target_model': 'expression',
                'model_id': work.pk,
                'target_model_id': expression.pk,
                'field_name': 'expressions',
                'label': 'Fassung',
                'multiplicity': 'multiple',
            },
        )
        self.assertEqual(response.status_code, 200)
        expression.refresh_from_db()
        self.assertEqual(expression.work, work)

    def test_work_update_rolls_back_expression_deletion_on_form_error(self):
        work = Work.objects.create()
        expression = Expression.objects.create(work=work)
        another_work = Work.objects.create(work_catalog_number='other')

        response = self.update_work(
            work,
            **{
                'delete-expression': str(expression.pk),
                'work_catalog_number': 'other',
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(Expression.objects.filter(pk=expression.pk).exists())
        self.assertTrue(Work.objects.filter(pk=another_work.pk).exists())


class LetterWorkflowTest(TestCase):

    def test_letter_create_redirects_to_update_and_persists_letter(self):
        response = self.client.get(reverse('edwoca:letter_create'))

        letter = Letter.objects.get()
        self.assertRedirects(
            response,
            reverse('edwoca:letter_update', kwargs={'pk': letter.pk}),
        )

    def test_letter_delete_removes_letter(self):
        letter = Letter.objects.create()

        response = self.client.post(
            reverse('edwoca:letter_delete', kwargs={'pk': letter.pk}),
        )

        self.assertRedirects(response, reverse('edwoca:letter_list'))
        self.assertFalse(Letter.objects.filter(pk=letter.pk).exists())


class ExpressionCreationWorkflowTest(TestCase):

    def test_central_create_menu_offers_expression_as_fassung(self):
        response = self.client.get(reverse('edwoca:work_list'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, reverse('edwoca:expression_create'))
        self.assertContains(response, 'Fassung')

    def test_expression_create_from_central_menu_creates_expression(self):
        url = reverse('edwoca:expression_create')

        page = self.client.get(url)
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, 'name="template_manifestation_search"')

        response = self.client.post(url, {})

        expression = Expression.objects.get()
        self.assertIsNone(expression.work)
        self.assertRedirects(
            response,
            reverse('edwoca:expression_update', kwargs={'pk': expression.pk}),
        )

    def test_expression_create_links_template_manifestation(self):
        url = reverse('edwoca:expression_create')
        template_manifestation = Manifestation.objects.create(
            source_title='Vorlagendruck',
            private_head_comment='Kommentar der Vorlage',
        )

        response = self.client.post(
            url,
            {'template_manifestation': template_manifestation.pk},
        )

        expression = Expression.objects.get()
        self.assertRedirects(
            response,
            reverse('edwoca:expression_update', kwargs={'pk': expression.pk}),
        )
        self.assertTrue(
            expression.manifestations.filter(pk=template_manifestation.pk).exists()
        )

    def test_expression_update_has_work_search_and_links_existing_work(self):
        expression = Expression.objects.create()
        work = Work.objects.create()

        response = self.client.get(
            reverse('edwoca:expression_update', kwargs={'pk': expression.pk})
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            f'id="search-container-expression-{expression.pk}-work"',
        )
        self.assertContains(response, '"target_model": "work"')
        self.assertContains(response, '"field_name": "work"')
        self.assertContains(response, 'Werke durchsuchen')

        response = self.client.post(
            reverse('edwoca:htmx_update'),
            {
                'app': 'edwoca',
                'model_name': 'expression',
                'target_app': 'edwoca',
                'target_model': 'work',
                'model_id': expression.pk,
                'target_model_id': work.pk,
                'field_name': 'work',
                'label': 'Werk',
                'multiplicity': 'single',
            },
        )
        self.assertEqual(response.status_code, 200)
        expression.refresh_from_db()
        self.assertEqual(expression.work, work)
