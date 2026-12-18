from django.test import TestCase
from django.urls import reverse
from ..models import (
    Expression,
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
