from datetime import date

from django.test import SimpleTestCase, override_settings
from django.utils import translation

from ..models import Period
from ..models.period_calculation import resolve_month, resolve_period


class ResolveAliasesTest(SimpleTestCase):

    def test_resolve_month_accepts_english_and_is_case_insensitive(self):
        with translation.override('en'):
            self.assertEqual(resolve_month('January'), 'january')
            self.assertEqual(resolve_month('DECEMBER'), 'december')

    def test_resolve_month_accepts_german_alias(self):
        with translation.override('de'):
            self.assertEqual(resolve_month('Januar'), 'january')
            self.assertEqual(resolve_month('dezember'), 'december')

    def test_resolve_month_rejects_unknown_month(self):
        with translation.override('en'):
            with self.assertRaises(Exception):
                resolve_month('not-a-month')

    def test_resolve_period_accepts_aliases(self):
        with translation.override('en'):
            self.assertEqual(resolve_period('Beginning'), 'beginning')
            self.assertEqual(resolve_period('FIRST HALF'), 'first half')
        with translation.override('de'):
            self.assertEqual(resolve_period('Anfang'), 'beginning')

    def test_resolve_period_rejects_unknown_period(self):
        with translation.override('en'):
            with self.assertRaises(Exception):
                resolve_period('sometime')


@override_settings(
    EDWOCA_FIXED_DATES={
        'birth': {'day': 22, 'month': 10, 'year': 1811},
        'death': {'day': 31, 'month': 7, 'year': 1886},
    }
)
class PeriodParseDisplayTest(SimpleTestCase):

    def parse(self, display, **kwargs):
        period = Period(display=display, **kwargs)
        with translation.override('en'):
            period.parse_display()
        return period

    def test_single_year(self):
        period = self.parse('1820')

        self.assertEqual(period.not_before, date(1820, 1, 1))
        self.assertEqual(period.not_after, date(1820, 12, 31))

    def test_year_range_with_slash_and_two_digit_end(self):
        period = self.parse('1820/21')

        self.assertEqual(period.not_before, date(1820, 1, 1))
        self.assertEqual(period.not_after, date(1821, 12, 31))

    def test_year_range_with_hyphen(self):
        period = self.parse('1820-1821')

        self.assertEqual(period.not_before, date(1820, 1, 1))
        self.assertEqual(period.not_after, date(1821, 12, 31))

    def test_year_range_with_en_dash_and_two_digit_end(self):
        period = self.parse('1820–21')

        self.assertEqual(period.not_before, date(1820, 1, 1))
        self.assertEqual(period.not_after, date(1821, 12, 31))

    def test_year_range_with_and(self):
        period = self.parse('1820 and 1821')

        self.assertEqual(period.not_before, date(1820, 1, 1))
        self.assertEqual(period.not_after, date(1821, 12, 31))

    def test_full_date_is_a_point_span(self):
        period = self.parse('01.05.1820')

        self.assertEqual(period.not_before, date(1820, 5, 1))
        self.assertEqual(period.not_after, date(1820, 5, 1))

    def test_month_and_year_covers_whole_month(self):
        period = self.parse('05.1820')
        leap_period = self.parse('02.1820')

        self.assertEqual(period.not_before, date(1820, 5, 1))
        self.assertEqual(period.not_after, date(1820, 5, 31))
        self.assertEqual(leap_period.not_before, date(1820, 2, 1))
        self.assertEqual(leap_period.not_after, date(1820, 2, 29))

    def test_before_uses_fixed_birth_date_as_lower_bound(self):
        period = self.parse('before 1820')

        self.assertEqual(period.not_before, date(1811, 10, 22))
        self.assertEqual(period.not_after, date(1819, 12, 31))

    def test_after_uses_fixed_death_date_as_upper_bound(self):
        period = self.parse('after 1820')

        self.assertEqual(period.not_before, date(1821, 1, 1))
        self.assertEqual(period.not_after, date(1886, 7, 31))

    def test_circa_expands_year_by_five_years(self):
        period = self.parse('circa 1820')
        around_period = self.parse('around 1820')

        for parsed in [period, around_period]:
            self.assertEqual(parsed.not_before, date(1815, 1, 1))
            self.assertEqual(parsed.not_after, date(1825, 12, 31))

    def test_circa_on_full_date_expands_by_five_days(self):
        period = self.parse('circa 01.05.1820')

        self.assertEqual(period.not_before, date(1820, 4, 26))
        self.assertEqual(period.not_after, date(1820, 5, 6))

    def test_inferred_brackets_are_detected_and_stripped(self):
        period = self.parse('[1820]')

        self.assertTrue(period.inferred)
        self.assertFalse(period.assumed)
        self.assertEqual(period.not_before, date(1820, 1, 1))
        self.assertEqual(period.not_after, date(1820, 12, 31))

    def test_assumed_token_is_detected_and_stripped(self):
        period = self.parse('1820[?]')

        self.assertTrue(period.assumed)
        self.assertFalse(period.inferred)
        self.assertEqual(period.not_before, date(1820, 1, 1))
        self.assertEqual(period.not_after, date(1820, 12, 31))

    def test_assumed_and_inferred_can_be_combined(self):
        period = self.parse('[1820][?]')

        self.assertTrue(period.assumed)
        self.assertTrue(period.inferred)

    def test_month_prefix_boundaries(self):
        beginning = self.parse('beginning january 1820')
        end = self.parse('end february 1820')

        self.assertEqual(beginning.not_before, date(1820, 1, 1))
        self.assertEqual(beginning.not_after, date(1820, 1, 10))
        self.assertEqual(end.not_before, date(1820, 2, 21))
        self.assertEqual(end.not_after, date(1820, 2, 29))

    def test_year_prefix_boundaries(self):
        beginning = self.parse('beginning 1820')
        end = self.parse('end 1820')

        self.assertEqual(beginning.not_before, date(1820, 1, 1))
        self.assertEqual(beginning.not_after, date(1820, 4, 30))
        self.assertEqual(end.not_before, date(1820, 9, 1))
        self.assertEqual(end.not_after, date(1820, 12, 31))

    def test_winter_spans_into_next_year(self):
        period = self.parse('winter 1849')

        self.assertEqual(period.not_before, date(1849, 12, 1))
        self.assertEqual(period.not_after, date(1850, 2, 28))

    def test_without_date_uses_full_fixed_range(self):
        period = self.parse('without date')
        without_year = self.parse('without year')

        for parsed in [period, without_year]:
            self.assertEqual(parsed.not_before, date(1811, 10, 22))
            self.assertEqual(parsed.not_after, date(1886, 7, 31))

    def test_unknown_decade_uses_full_fixed_range(self):
        period = self.parse('1820??')

        self.assertEqual(period.not_before, date(1811, 10, 22))
        self.assertEqual(period.not_after, date(1886, 7, 31))

    def test_imprecise_period_sets_open_qualifiers(self):
        period = self.parse(
            '1820',
            imprecision=Period.Imprecision.IMPRECISE,
        )

        self.assertEqual(period.start_qualifier, Period.StartQualifier.NOT_BEFORE)
        self.assertEqual(period.end_qualifier, Period.EndQualifier.NOT_AFTER)

    def test_unbalanced_opening_bracket_raises(self):
        with translation.override('en'):
            with self.assertRaises(Exception):
                Period(display='[1820').parse_display()

    def test_unbalanced_closing_bracket_raises(self):
        with translation.override('en'):
            with self.assertRaises(Exception):
                Period(display='1820]').parse_display()

    def test_german_aliases_are_parsed(self):
        with translation.override('de'):
            before = Period(display='vor 1820')
            before.parse_display()
            decade = Period(display='1820er')
            decade.parse_display()
            prefix = Period(display='Anfang Januar 1820')
            prefix.parse_display()

        self.assertEqual(before.not_after, date(1819, 12, 31))
        self.assertEqual(decade.not_before, date(1820, 1, 1))
        self.assertEqual(decade.not_after, date(1829, 12, 31))
        self.assertEqual(prefix.not_before, date(1820, 1, 1))
        self.assertEqual(prefix.not_after, date(1820, 1, 10))

    def test_render_detailed_formats_point_and_span(self):
        point = Period(display='1820', not_before=date(1820, 1, 1), not_after=date(1820, 1, 1))
        span = Period(display='1820', not_before=date(1820, 1, 1), not_after=date(1820, 12, 31))

        self.assertEqual(point.render_detailed(), '1820 (1820-01-01)')
        self.assertEqual(span.render_detailed(), '1820 (1820-01-01–1820-12-31)')
