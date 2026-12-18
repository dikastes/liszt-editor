from django.test import TestCase
from django.urls import reverse
from dmad_on_django.models import Corporation, Person, Place, Period
from ..models import Event, EventContributor, Expression, Work, WorkContributor


class EventModelTest(TestCase):

    def test_event_supports_multiple_places_and_contributors(self):
        event = Event.objects.create(period=Period.objects.create())
        place_one = Place.objects.create(interim_designator='Place one')
        place_two = Place.objects.create(interim_designator='Place two')
        person_one = Person.objects.create(interim_designator='Person one')
        person_two = Person.objects.create(interim_designator='Person two')

        event.places.add(place_one, place_two)
        EventContributor.objects.create(
            event=event,
            person=person_one,
            role=EventContributor.Role.COMPOSER,
        )
        EventContributor.objects.create(
            event=event,
            person=person_two,
            role=EventContributor.Role.WRITER,
        )

        self.assertEqual(event.places.count(), 2)
        self.assertEqual(event.contributors.count(), 2)
        self.assertEqual(
            event.contributor_relations.get(person=person_two).role,
            EventContributor.Role.WRITER,
        )

    def test_events_can_be_shared_between_work_and_expression(self):
        work = Work.objects.create()
        expression = Expression.objects.create(
            incipit_music='',
            incipit_text='',
            period_comment='',
            history='',
        )
        event_one = Event.objects.create(period=Period.objects.create())
        event_two = Event.objects.create(period=Period.objects.create())

        work.events.add(event_one, event_two)
        expression.events.add(event_one)

        self.assertEqual(work.events.count(), 2)
        self.assertEqual(list(expression.events.all()), [event_one])
        self.assertEqual(list(event_one.works.all()), [work])


class EventHistoryViewTest(TestCase):

    def setUp(self):
        self.work = Work.objects.create(history='old history')
        self.expression = Expression.objects.create(
            incipit_music='',
            incipit_text='',
            period_comment='',
            history='old expression history',
        )
        self.person = Person.objects.create(interim_designator='Contributor')
        self.place_one = Place.objects.create(interim_designator='Place one')
        self.place_two = Place.objects.create(interim_designator='Place two')

    def _event_post_data(self, event, **overrides):
        prefix = f'event-{event.pk}'
        data = {
            f'{prefix}-label': 'MN',
            f'{prefix}-event_type': 'PUB',
            f'{prefix}-display': '1900',
            f'{prefix}-time_mode': 'P',
            f'{prefix}-imprecision': 'P',
            f'{prefix}-start_qualifier': 'E',
            f'{prefix}-end_qualifier': 'E',
            f'{prefix}-not_before_year': '1900',
            f'{prefix}-not_before_month': '1',
            f'{prefix}-not_before_day': '1',
            f'{prefix}-inferred': 'False',
        }
        data.update(overrides)
        return data

    def test_history_views_render_for_work_and_expression(self):
        for name, obj in [
            ('work_history', self.work),
            ('expression_history', self.expression),
        ]:
            with self.subTest(name=name):
                response = self.client.get(
                    reverse(f'edwoca:{name}', kwargs={'pk': obj.pk})
                )
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, 'Entstehungsgeschichte')
                self.assertContains(response, 'Interner Kommentar')

    def test_work_history_adds_and_saves_multiple_events(self):
        url = reverse('edwoca:work_history', kwargs={'pk': self.work.pk})

        for expected_count in [1, 2]:
            response = self.client.post(url, {'add-event': ''})
            newest_event = self.work.events.order_by('-pk').first()
            self.assertRedirects(
                response,
                f'{url}?open_collapse={newest_event.pk}',
            )
            self.assertEqual(self.work.events.count(), expected_count)

        events = list(self.work.events.order_by('pk'))
        data = {
            'history': 'new history',
            'private_creation_comment': 'internal note',
        }
        data.update(self._event_post_data(events[0]))
        data.update(self._event_post_data(
            events[1],
            **{
                f'event-{events[1].pk}-display': '1901',
                f'event-{events[1].pk}-label': 'OC',
            }
        ))

        response = self.client.post(url, data)
        self.assertRedirects(response, url)

        self.work.refresh_from_db()
        events[0].refresh_from_db()
        events[1].refresh_from_db()
        self.assertEqual(self.work.history, 'new history')
        self.assertEqual(self.work.private_creation_comment, 'internal note')
        self.assertEqual(events[0].period.display, '1900')
        self.assertEqual(events[1].period.display, '1901')
        self.assertEqual(events[0].label, Event.Label.MENTION)
        self.assertEqual(events[1].label, Event.Label.OCCUPATION)

        response = self.client.get(url)
        self.assertContains(response, 'Erwähnung')
        self.assertContains(response, 'Beschäftigung')

    def test_expression_history_saves_texts_and_event(self):
        url = reverse('edwoca:expression_history', kwargs={'pk': self.expression.pk})
        self.client.post(url, {'add-event': ''})
        event = self.expression.events.get()

        data = {
            'history': 'expression history',
            'private_creation_comment': 'expression note',
        }
        data.update(self._event_post_data(event))
        response = self.client.post(url, data)

        self.assertRedirects(response, url)
        self.expression.refresh_from_db()
        event.refresh_from_db()
        self.assertEqual(self.expression.history, 'expression history')
        self.assertEqual(self.expression.private_creation_comment, 'expression note')
        self.assertEqual(event.period.display, '1900')

    def test_event_contributors_and_places_can_be_added_changed_and_removed(self):
        url = reverse('edwoca:work_history', kwargs={'pk': self.work.pk})
        self.client.post(url, {'add-event': ''})
        event = self.work.events.get()

        response = self.client.post(
            reverse('edwoca:htmx_update'),
            {
                'app': 'edwoca',
                'model_name': 'event',
                'target_app': 'dmad',
                'target_model': 'person',
                'model_id': event.pk,
                'target_model_id': self.person.pk,
                'field_name': 'contributors',
                'label': 'participants',
                'multiplicity': 'multiple',
            },
        )
        self.assertEqual(response.status_code, 200)
        relation = EventContributor.objects.get(event=event, person=self.person)

        data = self._event_post_data(event)
        data[f'event-contributor-{relation.pk}-role'] = 'WR'
        response = self.client.post(url, data)
        self.assertRedirects(response, url)
        relation.refresh_from_db()
        self.assertEqual(relation.role, EventContributor.Role.WRITER)

        for place in [self.place_one, self.place_two]:
            response = self.client.post(
                reverse('edwoca:htmx_update'),
                {
                    'app': 'edwoca',
                    'model_name': 'event',
                    'target_app': 'dmad',
                    'target_model': 'place',
                    'model_id': event.pk,
                    'target_model_id': place.pk,
                    'field_name': 'places',
                    'label': 'place',
                    'multiplicity': 'multiple',
                },
            )
            self.assertEqual(response.status_code, 200)
        self.assertEqual(set(event.places.all()), {self.place_one, self.place_two})

        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, f'name="event-{event.pk}-display"')
        self.assertContains(response, f'name="event-contributor-{relation.pk}-role"')
        self.assertContains(response, f'id="search-container-event-{event.pk}-contributors"')
        self.assertContains(response, f'id="search-container-event-{event.pk}-places"')
        self.assertContains(response, f'hx-get="{reverse("edwoca:htmx_search")}"')

        response = self.client.post(
            url,
            {'remove-place': f'{event.pk}:{self.place_one.pk}'},
        )
        self.assertRedirects(response, url)
        self.assertEqual(list(event.places.all()), [self.place_two])

        response = self.client.post(
            url,
            {'remove-contributor': relation.pk},
        )
        self.assertRedirects(response, url)
        self.assertFalse(EventContributor.objects.filter(pk=relation.pk).exists())

    def test_event_supports_corporation_contributors(self):
        url = reverse('edwoca:work_history', kwargs={'pk': self.work.pk})
        self.client.post(url, {'add-event': ''})
        event = self.work.events.get()
        corporation = Corporation.objects.create(interim_designator='Orchestra')

        response = self.client.post(
            reverse('edwoca:htmx_update'),
            {
                'app': 'edwoca',
                'model_name': 'event',
                'target_app': 'dmad',
                'target_model': 'corporation',
                'model_id': event.pk,
                'target_model_id': corporation.pk,
                'field_name': 'corporation_contributors',
                'label': 'participants',
                'multiplicity': 'multiple',
            },
        )
        self.assertEqual(response.status_code, 200)
        relation = EventContributor.objects.get(
            event=event,
            corporation=corporation,
        )
        self.assertIn(corporation, event.corporation_contributors.all())
        self.assertFalse(event.contributors.filter(pk=self.person.pk).exists())

        data = self._event_post_data(event)
        data[f'event-contributor-{relation.pk}-role'] = 'WR'
        response = self.client.post(url, data)
        self.assertRedirects(response, url)
        relation.refresh_from_db()
        self.assertEqual(relation.role, EventContributor.Role.WRITER)

        response = self.client.get(url)
        self.assertContains(
            response,
            f'id="search-container-event-{event.pk}-corporation_contributors"',
        )
        self.assertContains(response, 'Orchestra')

        response = self.client.post(url, {'remove-contributor': relation.pk})
        self.assertRedirects(response, url)
        self.assertFalse(EventContributor.objects.filter(pk=relation.pk).exists())

    def test_work_supports_corporation_contributors(self):
        corporation = Corporation.objects.create(interim_designator='Orchestra')
        add_url = reverse(
            'edwoca:work_corporation_contributor_add',
            kwargs={'pk': self.work.pk, 'corporation': corporation.pk},
        )

        response = self.client.get(add_url)
        self.assertContains(
            response,
            f'name="corporation" value="{corporation.pk}"',
            html=False,
        )
        self.assertContains(
            response,
            f'name="work" value="{self.work.pk}"',
            html=False,
        )

        response = self.client.post(
            add_url,
            {
                'person': '',
                'corporation': corporation.pk,
                'role': WorkContributor.Role.COMPOSER,
                'work': self.work.pk,
            },
        )
        self.assertRedirects(
            response,
            reverse('edwoca:work_contributors', kwargs={'pk': self.work.pk}),
        )
        relation = WorkContributor.objects.get(
            work=self.work,
            corporation=corporation,
        )
        self.assertEqual(relation.role, WorkContributor.Role.COMPOSER)
        self.assertIn(corporation, self.work.corporation_contributors.all())
        self.assertFalse(self.work.contributors.exists())

        response = self.client.get(
            reverse('edwoca:work_contributors', kwargs={'pk': self.work.pk})
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Orchestra')

        response = self.client.post(
            reverse(
                'edwoca:work_contributor_add',
                kwargs={'pk': self.work.pk, 'person': self.person.pk},
            ),
            {
                'person': self.person.pk,
                'corporation': '',
                'role': WorkContributor.Role.WRITER,
                'work': self.work.pk,
            },
        )
        self.assertRedirects(
            response,
            reverse('edwoca:work_contributors', kwargs={'pk': self.work.pk}),
        )
        self.assertTrue(
            WorkContributor.objects.filter(
                work=self.work,
                person=self.person,
            ).exists()
        )

    def test_open_event_collapses_are_kept_open_after_post(self):
        url = reverse('edwoca:work_history', kwargs={'pk': self.work.pk})
        self.client.post(url, {'add-event': ''})
        event_one = self.work.events.get()
        self.client.post(url, {'add-event': ''})
        event_two = self.work.events.exclude(pk=event_one.pk).get()

        data = {
            'history': 'new history',
            'private_creation_comment': 'internal note',
            'open_collapse': [str(event_one.pk), str(event_two.pk)],
        }
        data.update(self._event_post_data(event_one))
        data.update(self._event_post_data(event_two))

        response = self.client.post(url, data)
        expected_url = (
            f'{url}?open_collapse={event_one.pk}&open_collapse={event_two.pk}'
        )
        self.assertRedirects(response, expected_url)

        response = self.client.get(expected_url)
        self.assertEqual(
            response.context['open_collapse_ids'],
            [str(event_one.pk), str(event_two.pk)],
        )
        self.assertContains(
            response,
            f'name="open_collapse" value="{event_one.pk}" checked',
        )
        self.assertContains(
            response,
            f'name="open_collapse" value="{event_two.pk}" checked',
        )

        response = self.client.post(
            url,
            {'add-event': '', 'open_collapse': str(event_one.pk)},
        )
        new_event = self.work.events.exclude(
            pk__in=[event_one.pk, event_two.pk]
        ).get()
        self.assertRedirects(
            response,
            f'{url}?open_collapse={event_one.pk}&open_collapse={new_event.pk}',
        )

        response = self.client.post(
            url,
            {
                'remove-event': event_one.pk,
                'open_collapse': [str(event_one.pk), str(event_two.pk)],
            },
        )
        self.assertRedirects(response, f'{url}?open_collapse={event_two.pk}')

    def test_removing_event_keeps_event_shared_with_expression(self):
        event = Event.objects.create(period=Period.objects.create())
        self.work.events.add(event)
        self.expression.events.add(event)
        url = reverse('edwoca:work_history', kwargs={'pk': self.work.pk})

        response = self.client.post(url, {'remove-event': event.pk})

        self.assertRedirects(response, url)
        self.assertFalse(self.work.events.filter(pk=event.pk).exists())
        self.assertTrue(Event.objects.filter(pk=event.pk).exists())
        self.assertTrue(self.expression.events.filter(pk=event.pk).exists())

        expression_url = reverse(
            'edwoca:expression_history', kwargs={'pk': self.expression.pk}
        )
        response = self.client.post(expression_url, {'remove-event': event.pk})
        self.assertRedirects(response, expression_url)
        self.assertFalse(Event.objects.filter(pk=event.pk).exists())
