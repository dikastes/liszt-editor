from django.test import TestCase
from django.urls import reverse
from ..models import Person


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
