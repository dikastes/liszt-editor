from django.test import TestCase
from django.urls import reverse
from ..models import Person, Work


class LinkGNDTest(TestCase):

    def test_gnd_link_workflow(self):
        p = Person.objects.create()

        url = reverse('dmad_on_django:person_link', kwargs={'pk': p.pk})

        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)


class CreateViewMenuTest(TestCase):

    def test_create_view_hides_entity_menu(self):
        response = self.client.get(reverse('dmad_on_django:person_create'))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, '<ul class="menu">')


class WorkCategoryTest(TestCase):

    def test_work_stores_category(self):
        work = Work.objects.create(
            interim_designator='Sinfonie',
            category=Work.Category.MUSIC,
        )

        self.assertEqual(work.category, Work.Category.MUSIC)
        self.assertIn(work.get_category_display(), work.get_index_title())

    def test_work_update_view_exposes_and_saves_category(self):
        work = Work.objects.create(interim_designator='Novel')
        url = reverse('dmad_on_django:work_update', kwargs={'pk': work.pk})

        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id_category')

        response = self.client.post(url, {
            'category': Work.Category.LITERATURE,
        })
        self.assertRedirects(response, url)
        work.refresh_from_db()
        self.assertEqual(work.category, Work.Category.LITERATURE)

    def test_work_create_view_exposes_category(self):
        response = self.client.get(reverse('dmad_on_django:work_create'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id_category')
