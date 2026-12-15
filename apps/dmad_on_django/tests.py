import ast
import inspect

from django.test import TestCase
from django.urls import reverse

from . import registry
from .models import Period, Person


class ReverseLinkRegistryTest(TestCase):

    def setUp(self):
        self.model = Period
        self.obj = Period(pk=1)

    def tearDown(self):
        for key in ['test-a', 'test-b', 'test-empty', 'test-none']:
            registry.unregister(self.model, key)

    def test_links_are_sorted_by_order(self):
        registry.register(
            self.model, 'test-b',
            lambda obj: registry.ReverseLink('B', '/b/', count=1),
            order=20,
        )
        registry.register(
            self.model, 'test-a',
            lambda obj: registry.ReverseLink('A', '/a/', count=1),
            order=10,
        )

        self.assertEqual(
            [link.label for link in registry.get_links(self.obj)],
            ['A', 'B'],
        )

    def test_empty_links_are_hidden_by_default(self):
        registry.register(
            self.model, 'test-empty',
            lambda obj: registry.ReverseLink('Empty', '/empty/', count=0),
        )

        self.assertEqual(registry.get_links(self.obj), [])

    def test_empty_links_can_be_shown(self):
        registry.register(
            self.model, 'test-empty',
            lambda obj: registry.ReverseLink(
                'Empty', '/empty/', count=0, show_empty=True
            ),
        )

        self.assertEqual(
            [link.label for link in registry.get_links(self.obj)],
            ['Empty'],
        )

    def test_none_links_are_ignored(self):
        registry.register(self.model, 'test-none', lambda obj: None)

        self.assertEqual(registry.get_links(self.obj), [])

    def test_registration_is_idempotent(self):
        registry.register(
            self.model, 'test-a',
            lambda obj: registry.ReverseLink('First', '/first/', count=1),
        )
        registry.register(
            self.model, 'test-a',
            lambda obj: registry.ReverseLink('Second', '/second/', count=1),
        )

        links = registry.get_links(self.obj)
        self.assertEqual(len(links), 1)
        self.assertEqual(links[0].label, 'Second')

    def test_unregister_removes_link(self):
        registry.register(
            self.model, 'test-a',
            lambda obj: registry.ReverseLink('A', '/a/', count=1),
        )
        registry.unregister(self.model, 'test-a')

        self.assertEqual(registry.get_links(self.obj), [])

    def test_reset_removes_all_links(self):
        backup = {model: dict(entries) for model, entries in registry._registry.items()}
        try:
            registry.reset()
            self.assertEqual(registry.get_links(self.obj), [])
        finally:
            registry._registry.clear()
            registry._registry.update(backup)

    def test_registry_does_not_import_dependent_apps(self):
        source = inspect.getsource(registry)
        tree = ast.parse(source)
        imported = set()

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported.add(node.module)

        for module in imported:
            self.assertFalse(
                module.startswith(('edwoca', 'dmrism', 'bib')),
                f'registry must not import {module}',
            )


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
