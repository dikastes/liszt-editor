from unittest.mock import MagicMock, patch

from django.test import TestCase
from django.urls import reverse
from ..models import (
    Expression,
    Manifestation,
    Work,
)


class ExpressionTitleTest(TestCase):

    def test_expression_title_uses_fallback_in_body(self):
        expression = Expression.objects.create()
        self.assertEqual(expression.title_prefix, '')
        self.assertEqual(expression.title_body, '<< ohne Titel >>')
        self.assertEqual(expression.title_suffix, '')
        self.assertEqual(str(expression), '<< ohne Titel >>')
        self.assertEqual(
            str(Expression.objects.create(working_title='Titel')),
            'Titel',
        )

    def test_expression_page_title_uses_title_body(self):
        expression = Expression.objects.create()
        response = self.client.get(reverse(
            'edwoca:expression_update',
            kwargs={'pk': expression.pk},
        ))
        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            '&lt;&lt; ohne Titel &gt;&gt;',
        )
        self.assertContains(response, 'LQWV-Nummer')
        self.assertContains(response, 'GND-Nummer')
        self.assertContains(response, 'musikalisches Incipit')
        self.assertContains(response, 'Handschriften')
        self.assertContains(response, 'Drucke')
        self.assertContains(response, 'Zustand')
        self.assertContains(response, 'Vollständigkeit')
        self.assertContains(response, '🚧 GND-Nummer 🚧')

    def test_work_and_expression_navigation_lists_related_entries(self):
        work = Work.objects.create()
        expression = Expression.objects.create(work=work)
        sibling_expression = Expression.objects.create(work=work)

        work_response = self.client.get(
            reverse('edwoca:work_update', kwargs={'pk': work.pk})
        )
        self.assertContains(
            work_response,
            reverse('edwoca:work_update', kwargs={'pk': work.pk}),
        )
        self.assertContains(
            work_response,
            reverse('edwoca:expression_update', kwargs={'pk': expression.pk}),
        )
        self.assertContains(
            work_response,
            reverse('edwoca:expression_update', kwargs={'pk': sibling_expression.pk}),
        )

        expression_response = self.client.get(
            reverse('edwoca:expression_update', kwargs={'pk': expression.pk})
        )
        self.assertContains(
            expression_response,
            reverse('edwoca:work_update', kwargs={'pk': work.pk}),
        )
        self.assertContains(
            expression_response,
            reverse('edwoca:expression_update', kwargs={'pk': sibling_expression.pk}),
        )

    def test_relation_search_labels_are_translated(self):
        work = Work.objects.create()
        expression = Expression.objects.create()

        work_response = self.client.get(
            reverse('edwoca:work_relations', kwargs={'pk': work.pk})
        )
        self.assertContains(work_response, 'übergeordnetes Werk')
        self.assertContains(work_response, 'Werke durchsuchen')

        expression_response = self.client.get(
            reverse('edwoca:expression_relations', kwargs={'pk': expression.pk})
        )
        self.assertContains(expression_response, 'übergeordnete Fassung')
        self.assertContains(expression_response, 'Fassungen durchsuchen')


class ExpressionUpdateTest(TestCase):

    def setUp(self):
        self.expression = Expression.objects.create()
        self.manuscript = Manifestation.objects.create(
            source_title='Manuskript A',
            is_singleton=True,
        )
        self.print = Manifestation.objects.create(
            source_title='Druck B',
            is_singleton=False,
        )
        self.expression.manifestations.add(self.manuscript, self.print)

    def get_url(self):
        return reverse(
            'edwoca:expression_update',
            kwargs={'pk': self.expression.pk},
        )

    def test_manuscripts_and_prints_are_listed_separately_below_work(self):
        response = self.client.get(self.get_url())

        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context['manuscripts']), [self.manuscript])
        self.assertEqual(list(response.context['prints']), [self.print])

        html = response.content.decode()
        self.assertRegex(
            html,
            r'(?s)<h2[^>]*>\s*Werk\s*</h2>.*'
            r'<h3[^>]*>\s*Handschriften\s*</h3>.*'
            r'<h3[^>]*>\s*Drucke\s*</h3>.*'
            r'<label[^>]*>.*Zustand.*</label>',
        )
        self.assertContains(response, 'Manuskript A')
        self.assertContains(response, 'Druck B')
        self.assertContains(
            response,
            reverse(
                'edwoca:manifestation_update',
                kwargs={'pk': self.manuscript.pk},
            ),
        )
        self.assertContains(
            response,
            reverse(
                'edwoca:manifestation_update',
                kwargs={'pk': self.print.pk},
            ),
        )

    def test_manifestation_search_fields_are_rendered(self):
        response = self.client.get(self.get_url())
        html = response.content.decode()

        self.assertContains(
            response,
            f'id="search-container-expression-{self.expression.pk}-manuscripts"',
        )
        self.assertContains(
            response,
            f'id="search-container-expression-{self.expression.pk}-prints"',
        )
        self.assertIn('"field_name": "manifestations"', html)
        self.assertIn('"search_key": "manuscripts"', html)
        self.assertIn('"search_key": "prints"', html)
        self.assertIn('"is_singleton": "true"', html)
        self.assertIn('"is_singleton": "false"', html)
        self.assertContains(response, 'Handschriften durchsuchen')
        self.assertContains(response, 'Drucke durchsuchen')
        self.assertContains(response, 'name="remove-manifestation"')

    def test_manifestations_can_be_added_via_htmx_and_removed(self):
        added_manuscript = Manifestation.objects.create(
            source_title='Neue Handschrift',
            is_singleton=True,
        )

        response = self.client.post(
            reverse('edwoca:htmx_update'),
            {
                'app': 'edwoca',
                'model_name': 'expression',
                'target_app': 'edwoca',
                'target_model': 'manifestation',
                'model_id': self.expression.pk,
                'target_model_id': added_manuscript.pk,
                'field_name': 'manifestations',
                'label': 'Handschriften',
                'multiplicity': 'multiple',
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn(added_manuscript, self.expression.manifestations.all())

        response = self.client.post(
            self.get_url(),
            {'remove-manifestation': added_manuscript.pk},
        )

        self.assertRedirects(response, self.get_url())
        self.assertNotIn(added_manuscript, self.expression.manifestations.all())
        self.assertIn(self.manuscript, self.expression.manifestations.all())
        self.assertIn(self.print, self.expression.manifestations.all())

    def test_condition_choices_are_translated_and_can_be_saved(self):
        response = self.client.get(self.get_url())

        self.assertContains(response, 'Zustand')
        for value, label in (
            ('FR', 'fragmentarisch'),
            ('VI', 'virtuell'),
            ('NT', 'nicht überliefert'),
        ):
            self.assertContains(response, f'<option value="{value}">{label}</option>')

        response = self.client.post(
            self.get_url(),
            {'condition': Expression.Condition.VIRTUAL},
        )

        self.assertRedirects(response, self.get_url())
        self.expression.refresh_from_db()
        self.assertEqual(self.expression.condition, Expression.Condition.VIRTUAL)


class HtmxSearchFilterTest(TestCase):

    def search(self, is_singleton):
        searchqueryset = MagicMock()
        filtered = searchqueryset.models.return_value
        final_results = MagicMock()
        final_results.__iter__.return_value = iter([])
        filtered.filter.return_value.__getitem__.return_value = final_results
        filtered.__getitem__.return_value = final_results
        search_form = MagicMock()
        search_form.is_valid.return_value = True
        search_form.search.return_value = searchqueryset

        with patch('edwoca.views.base.SearchForm', return_value=search_form):
            response = self.client.get(
                reverse('edwoca:htmx_search'),
                {
                    'q': 'Test',
                    'app': 'edwoca',
                    'target_app': 'edwoca',
                    'target_model': 'manifestation',
                    'model_name': 'expression',
                    'model_id': '1',
                    'field_name': 'manifestations',
                    'search_key': 'manuscripts',
                    'label': 'Handschriften',
                    'multiplicity': 'multiple',
                    'is_singleton': is_singleton,
                },
            )

        return response, filtered

    def test_htmx_search_filters_manuscripts_and_prints_by_is_singleton(self):
        for value, expected in (('true', True), ('false', False)):
            with self.subTest(is_singleton=value):
                response, filtered = self.search(value)
                self.assertEqual(response.status_code, 200)
                filtered.filter.assert_called_once_with(is_singleton=expected)

    def test_htmx_search_does_not_filter_other_searches(self):
        response, filtered = self.search('')

        self.assertEqual(response.status_code, 200)
        filtered.filter.assert_not_called()


"""
class TitleModelTests(TestCase):
    title = 'example title'
    language = Language['DE']
    status = Status.PRIMARY
    expected = '<title lang="de">%s</title>' % title

    def test_title_yields_correct_mei(self):
        future_title = Title(
            title=self.title,
            language=self.language,
            status=self.status
        )

        self.assertEquals(
            ET.tostring(future_title.to_mei()),
            self.expected.encode(encoding='utf-8')
        )

    def test_alternative_title_is_rendered_correctly_in_mei(self):
        status = Status.ALTERNATIVE
        future_title = Title(
            title=self.title,
            language=self.language,
            status=status
        )
        expected = '<title type="alternative" lang="de">%s</title>' % self.title

        self.assertEquals(
            ET.tostring(future_title.to_mei()),
            expected.encode(encoding='utf-8')
        )

class ContributorModelTests(TestCase):
    name = 'example name'
    gnd_id = '125Y'
    work_catalog_number = 'A3'
    role = Contributor.Role.COMPOSER
    expected = '<persName role="%s" auth="GND" auth.uri="d-nb.info/gnd" codedval="%s">%s</persName>' % \
        (role, gnd_id, name)

    def test_contributor_yields_correct_mei(self):
        future_person = Person(name=self.name, gnd_id=self.gnd_id)
        future_work = Work(id=1, gnd_id=self.gnd_id, work_catalog_number=self.work_catalog_number)
        future_work.save()
        future_work.titles.create(
            title=TitleModelTests.title,
            language=TitleModelTests.language,
            status=TitleModelTests.status
                )
        future_contributor = Contributor(person=future_person, work=future_work, role=self.role)

        self.assertEquals(
            ET.tostring(future_contributor.to_mei()),
            self.expected.encode(encoding='utf-8')
        )

class WorkModelTests(TestCase):
    gnd_id = '123X'
    work_catalog_number = 'A3'
    history = 'example history'

    def test_work_yields_correct_mei(self):
        future_work = Work(
            id = 1,
            gnd_id = self.gnd_id,
            work_catalog_number = self.work_catalog_number,
            history = self.history
        )
        future_work.save()

        future_work.titles.create(
            title=TitleModelTests.title,
            language=TitleModelTests.language,
            status=TitleModelTests.status
        )

        expected = '<work>%s<identifier label="GND">%s</identifier><identifier label="LQWV">%s</identifier><history>%s</history></work>' % \
            (
                TitleModelTests.expected,
                self.gnd_id,
                self.work_catalog_number,
                self.history
            )

        self.assertEquals(
            ET.tostring(future_work.to_mei()),
            expected.encode(encoding='utf-8')
        )
"""
