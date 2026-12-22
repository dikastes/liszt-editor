import re
from django.test import TestCase
from django.urls import reverse
from ..models import (
    Expression,
    Movement,
    Meter,
)


class MovementMeterTest(TestCase):

    def setUp(self):
        self.expression = Expression.objects.create(
            incipit_music='',
            incipit_text='',
            period_comment='',
            history='',
        )
        self.movement = Movement.objects.create(expression=self.expression)

    def test_add_update_and_remove_multiple_meters(self):
        url = reverse('edwoca:expression_movements', kwargs={'pk': self.expression.pk})

        response = self.client.post(url, {'add-meter': self.movement.pk})
        self.assertRedirects(response, url)
        self.assertEqual(self.movement.meters.count(), 1)

        response = self.client.post(url, {'add-meter': self.movement.pk})
        self.assertRedirects(response, url)
        self.assertEqual(self.movement.meters.count(), 2)

        first_meter, second_meter = self.movement.meters.order_by('pk')
        response = self.client.post(url, {
            f'movement-{self.movement.pk}-title': 'Satz 1',
            f'meter-{first_meter.pk}-numerator': '3',
            f'meter-{first_meter.pk}-denominator': '4',
            f'meter-{first_meter.pk}-symbol': '',
            f'meter-{second_meter.pk}-numerator': '6',
            f'meter-{second_meter.pk}-denominator': '8',
            f'meter-{second_meter.pk}-symbol': '',
        })
        self.assertRedirects(response, url)

        first_meter.refresh_from_db()
        second_meter.refresh_from_db()
        self.assertEqual((first_meter.numerator, first_meter.denominator), (3, 4))
        self.assertEqual((second_meter.numerator, second_meter.denominator), (6, 8))

        response = self.client.post(url, {
            f'movement-{self.movement.pk}-title': 'Satz 1',
            f'meter-{first_meter.pk}-numerator': '3',
            f'meter-{first_meter.pk}-denominator': '4',
            f'meter-{first_meter.pk}-symbol': '',
            'delete-meter': second_meter.pk,
        })
        self.assertRedirects(response, url)
        self.assertFalse(Meter.objects.filter(pk=second_meter.pk).exists())
        self.assertEqual(self.movement.meters.count(), 1)

    def test_meter_symbol_requests_set_numeric_fields_to_zero(self):
        meter = Meter.objects.create(
            movement=self.movement,
            numerator=3,
            denominator=4,
        )

        common_url = reverse(
            'edwoca:meter_symbol',
            kwargs={'pk': meter.pk, 'symbol': 'common'},
        )
        response = self.client.post(common_url)

        self.assertEqual(response.status_code, 200)
        meter.refresh_from_db()
        self.assertEqual(meter.symbol, Meter.Symbol.COMMON)
        self.assertEqual(meter.numerator, 0)
        self.assertEqual(meter.denominator, 0)

        html = response.content.decode()
        clear_url = reverse(
            'edwoca:meter_symbol',
            kwargs={'pk': meter.pk, 'symbol': 'clear'},
        )
        cut_url = reverse(
            'edwoca:meter_symbol',
            kwargs={'pk': meter.pk, 'symbol': 'cut'},
        )
        self.assertIn(f'id="meter-{meter.pk}"', html)
        self.assertIn(clear_url, html)
        self.assertNotIn(cut_url, html)
        self.assertIn('value="0"', html)
        self.assertNotIn(' hidden"', html)
        self.assertIn('opacity-50', html)
        self.assertIn('aria-disabled="true"', html)
        for field_name in ('numerator', 'denominator'):
            match = re.search(
                rf'<input[^>]*name="meter-{meter.pk}-{field_name}"[^>]*>',
                html,
            )
            self.assertIsNotNone(match)
            self.assertIn('disabled', match.group(0))

        cut_url = reverse(
            'edwoca:meter_symbol',
            kwargs={'pk': meter.pk, 'symbol': 'cut'},
        )
        response = self.client.post(cut_url)

        self.assertEqual(response.status_code, 200)
        meter.refresh_from_db()
        self.assertEqual(meter.symbol, Meter.Symbol.CUT)
        self.assertEqual(meter.numerator, 0)
        self.assertEqual(meter.denominator, 0)
        self.assertNotIn(common_url, response.content.decode())

        clear_url = reverse(
            'edwoca:meter_symbol',
            kwargs={'pk': meter.pk, 'symbol': 'clear'},
        )
        response = self.client.post(clear_url)

        self.assertEqual(response.status_code, 200)
        meter.refresh_from_db()
        self.assertIsNone(meter.symbol)
        html = response.content.decode()
        self.assertIn(common_url, html)
        self.assertIn(cut_url, html)
        self.assertNotIn(clear_url, html)

    def test_movement_page_renders_meter_controls(self):
        meter = Meter.objects.create(
            movement=self.movement,
            numerator=3,
            denominator=4,
        )
        response = self.client.get(reverse(
            'edwoca:expression_movements',
            kwargs={'pk': self.expression.pk},
        ))

        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        self.assertIn(f'id="meter-{meter.pk}"', html)
        self.assertIn('name="add-meter"', html)
        self.assertIn('value="3"', html)
        self.assertIn('value="4"', html)
        self.assertIn(
            reverse('edwoca:meter_symbol', kwargs={'pk': meter.pk, 'symbol': 'common'}),
            html,
        )
        self.assertIn(
            reverse('edwoca:meter_symbol', kwargs={'pk': meter.pk, 'symbol': 'cut'}),
            html,
        )

    def test_open_collapses_are_preserved_on_post(self):
        url = reverse('edwoca:expression_movements', kwargs={'pk': self.expression.pk})
        other_movement = Movement.objects.create(expression=self.expression)

        response = self.client.post(url, {
            f'movement-{self.movement.pk}-title': 'Satz 1',
            'open-collapse': self.movement.pk,
        })

        expected_url = f'{url}?open-collapse={self.movement.pk}'
        self.assertRedirects(response, expected_url)

        response = self.client.get(expected_url)
        html = response.content.decode()
        self.assertIn(
            f'value="{self.movement.pk}" form="form" checked',
            html,
        )
        self.assertNotIn(
            f'value="{other_movement.pk}" form="form" checked',
            html,
        )

    def test_movement_metronome_can_be_saved_and_rendered(self):
        url = reverse('edwoca:expression_movements', kwargs={'pk': self.expression.pk})
        prefix = f'movement-{self.movement.pk}'

        response = self.client.post(url, {
            f'{prefix}-title': 'Satz 1',
            f'{prefix}-metronome_note_value': Movement.NoteValue.QUARTER,
            f'{prefix}-metronome_time_value': '120',
        })

        self.assertRedirects(response, url)
        self.movement.refresh_from_db()
        self.assertEqual(
            self.movement.metronome_note_value,
            Movement.NoteValue.QUARTER,
        )
        self.assertEqual(self.movement.metronome_time_value, '120')

        page = self.client.get(url)
        html = page.content.decode()
        self.assertIn(f'name="{prefix}-metronome_note_value"', html)
        self.assertIn(f'name="{prefix}-metronome_time_value"', html)
        self.assertIn('value="120"', html)
        for note_value in ('whole', 'half', 'quarter', 'eighth'):
            self.assertIn(f'value="{note_value}"', html)

        response = self.client.post(url, {
            f'{prefix}-title': 'Satz 1',
            f'{prefix}-metronome_note_value': 'sixteenth',
            f'{prefix}-metronome_time_value': '80',
        })
        self.assertEqual(response.status_code, 200)
        self.movement.refresh_from_db()
        self.assertEqual(
            self.movement.metronome_note_value,
            Movement.NoteValue.QUARTER,
        )

    def test_movement_form_labels_and_meter_field_classes(self):
        meter = Meter.objects.create(
            movement=self.movement,
            numerator=3,
            denominator=4,
        )
        response = self.client.get(reverse(
            'edwoca:expression_movements',
            kwargs={'pk': self.expression.pk},
        ))

        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        for value, label in (
            ('whole', 'Ganze'),
            ('half', 'Halbe'),
            ('quarter', 'Viertel'),
            ('eighth', 'Achtel'),
        ):
            self.assertIn(f'<option value="{value}">{label}</option>', html)
        self.assertIn('Note', html)
        self.assertIn('Musikalisches Incipit', html)
        self.assertIn('Textincipit', html)
        self.assertNotIn('musical incipit', html)
        self.assertNotIn('textual incipit', html)
        self.assertNotIn('Metronom', html)
        self.assertNotIn('text-center', html)
        self.assertNotIn('<h3', html)
        for field_name in ('numerator', 'denominator'):
            match = re.search(
                rf'<input[^>]*name="meter-{meter.pk}-{field_name}"[^>]*>',
                html,
            )
            self.assertIsNotNone(match)

    def test_movement_subtitle_is_saved_and_rendered_below_title(self):
        url = reverse('edwoca:expression_movements', kwargs={'pk': self.expression.pk})
        prefix = f'movement-{self.movement.pk}'

        response = self.client.post(url, {
            f'{prefix}-title': 'Satz 1',
            f'{prefix}-subtitle': 'Untertitel 1',
        })

        self.assertRedirects(response, url)
        self.movement.refresh_from_db()
        self.assertEqual(self.movement.subtitle, 'Untertitel 1')

        html = self.client.get(url).content.decode()
        self.assertIn('Untertitel', html)
        title_position = html.index(f'name="{prefix}-title"')
        subtitle_position = html.index(f'name="{prefix}-subtitle"')
        language_position = html.index(f'name="{prefix}-language"')
        self.assertLess(title_position, subtitle_position)
        self.assertLess(subtitle_position, language_position)
        self.assertIn('Untertitel 1', html)

    def test_movement_has_no_extent_field(self):
        response = self.client.get(reverse(
            'edwoca:expression_movements',
            kwargs={'pk': self.expression.pk},
        ))

        self.assertEqual(response.status_code, 200)
        self.assertNotIn(
            'extent',
            [field.name for field in Movement._meta.get_fields()],
        )
        movement_form = response.context['movement_sections'][0]['form']
        self.assertNotIn('extent', movement_form.fields)
        self.assertNotContains(
            response,
            f'name="movement-{self.movement.pk}-extent"',
        )

    def test_meter_with_symbol_saves_without_numeric_fields(self):
        url = reverse('edwoca:expression_movements', kwargs={'pk': self.expression.pk})
        meter = Meter.objects.create(
            movement=self.movement,
            numerator=3,
            denominator=4,
        )

        response = self.client.post(url, {
            f'movement-{self.movement.pk}-title': 'Satz 1',
            f'meter-{meter.pk}-symbol': 'common',
        })

        self.assertRedirects(response, url)
        meter.refresh_from_db()
        self.assertEqual(meter.symbol, Meter.Symbol.COMMON)
        self.assertEqual(meter.numerator, 0)
        self.assertEqual(meter.denominator, 0)

    def test_movements_are_shown_under_expression_characteristics_menu_entry(self):
        url = reverse(
            'edwoca:expression_movements',
            kwargs={'pk': self.expression.pk},
        )
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        menu_start = html.index('<ul class="menu p-0 flex-1">')
        menu_end = html.index('</ul>', menu_start)
        menu_html = html[menu_start:menu_end]

        self.assertIn('Expressionsspezifika', menu_html)
        self.assertIn(url, menu_html)
        self.assertIn('class="active"', menu_html)
        self.assertNotIn('Sätze', menu_html)
        self.assertNotIn('<details', menu_html)
        self.assertIn('Sätze', html[menu_end:])
