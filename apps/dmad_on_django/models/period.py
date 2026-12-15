from .period_calculation import MONTHS, PERIOD_CODES, resolve_month, resolve_period
from dateutil.relativedelta import relativedelta
from calendar import monthrange
from django.utils.translation import gettext_lazy as _
from django.db import models
from django.conf import settings
import re
from re import split
from datetime import date, datetime, timedelta
from .base import DocumentationStatusMixin


class Period(DocumentationStatusMixin):
    class Imprecision(models.TextChoices):
        IMPRECISE = 'I', _('imprecise')
        PRECISE = 'P', _('precise')
    class TimeMode(models.TextChoices):
        POINT = 'P', _('point')
        SPAN = 'S', _('span')
    class StartQualifier(models.TextChoices):
        NOT_BEFORE = 'N', _('not before')
        EXACT = 'E', _('exact')
    class EndQualifier(models.TextChoices):
        NOT_AFTER = 'N', _('not after')
        EXACT = 'E', _('exact')

    not_before = models.DateField(
            null=True,
            blank=True,
            verbose_name = _("start")
        )
    not_after = models.DateField(
            null=True,
            blank=True,
            verbose_name = _("end")
        )
    display = models.TextField(
            null=True,
            blank=True,
            verbose_name = _("standardized date")
        )
    time_mode = models.CharField(
            max_length = 1,
            choices = TimeMode.choices,
            default = TimeMode.POINT,
            verbose_name = _("time mode")
        )
    start_qualifier = models.CharField(
            max_length = 1,
            choices = StartQualifier.choices,
            default = StartQualifier.NOT_BEFORE,
            verbose_name = _("not before mode"),
            null = True,
            blank = True
        )
    end_qualifier = models.CharField(
            max_length = 1,
            choices = EndQualifier.choices,
            default = EndQualifier.NOT_AFTER,
            verbose_name = _("not after mode"),
            null = True,
            blank = True
        )
    imprecision = models.CharField(
            max_length = 1,
            choices = Imprecision.choices,
            default = Imprecision.IMPRECISE,
            verbose_name = _("imprecision"),
        )

    def get_copy(self):
        return Period.objects.create(
            not_before=self.not_before,
            not_after=self.not_after,
            display=self.display,
            time_mode=self.time_mode,
            start_qualifier=self.start_qualifier,
            end_qualifier=self.end_qualifier,
            imprecision=self.imprecision,
            assumed=self.assumed,
            inferred=self.inferred,
        )

    def render_detailed(self):
        if self.not_before == self.not_after:
            return f"{self.display} ({self.not_before})"
        return f"{self.display} ({self.not_before}–{self.not_after})"

    def __str__(self):
        return self.display or ''

    def parse_display(self):

        self.initialize_patterns()

        if self.imprecision == Period.Imprecision.IMPRECISE:
            self.start_qualifier = Period.StartQualifier.NOT_BEFORE
            self.end_qualifier = Period.EndQualifier.NOT_AFTER

        ASSUMED_TOKEN = '[?]'
        display_value = self.display or ''
        INFERRED_TOKEN = ']'

        if ASSUMED_TOKEN in display_value:
            self.assumed = True
            display_value = display_value.replace(ASSUMED_TOKEN, '').strip()
        else:
            self.assumed = False
        if INFERRED_TOKEN in display_value:
            self.inferred = True
        else:
            self.inferred = False

        if '[' in display_value:
            if ']' in display_value:
                display_value = display_value.replace('[', '').replace(']', '').strip()
            else:
                raise Exception('Invalid display date. A [ was provided but no ].')
        if '[' not in display_value and ']' in display_value:
            raise Exception('Invalid display date. A ] was provided but no [.')

        # 2 dates
        if '/' in display_value:
            if self.year_pattern.match(display_value):
                dates = [ display_value ]
            else:
                dates = [ date.strip() for date in display_value.split('/') ]
                if len(dates[1]) == 2:
                    dates[1] = dates[0][:2] + dates[1]
        elif '-' in display_value:
            dates = [ date.strip() for date in display_value.split('-') ]
            if len(dates[1]) == 2:
                dates[1] = dates[0][:2] + dates[1]
        elif '–' in display_value:
            dates = [ date.strip() for date in display_value.split('–') ]
            if len(dates[1]) == 2:
                dates[1] = dates[0][:2] + dates[1]
        elif str(_('and')) in display_value:
            dates = [ date.strip() for date in display_value.split(str(_('and'))) ]
        else:
            dates = [ display_value ]

        before_string = _('before')
        after_string = _('after')
        circa_string1 = _('circa')
        circa_string2 = _('around')

        if str(circa_string1) in dates[0] or str(circa_string2) in dates[0]:
            raw_date = dates[0].replace(str(circa_string1), '').replace(str(circa_string2), '')
            self.not_before = self._parse_date(raw_date, 'lower')
            self.not_after = self._parse_date(raw_date, 'upper')
            if len(raw_date.split('.')) == 3:
                self.not_before = self.not_before - timedelta(days=5)
                self.not_after = self.not_after + timedelta(days=5)
            if len(raw_date.split('.')) == 2:
                self.not_before = self.not_before - relativedelta(months=1)
                self.not_after = self.not_after + relativedelta(months=1)
            if len(raw_date.split('.')) == 1:
                self.not_before = self.not_before - relativedelta(years=5)
                self.not_after = self.not_after + relativedelta(years=5)
        elif str(before_string) in dates[0]:
            self.not_before = self.earliest
            self.not_after = self._parse_date(dates[0].replace(str(before_string), ''), 'lower') - timedelta(days=1)
        elif str(after_string) in dates[0]:
            self.not_before = self._parse_date(dates[0].replace(str(after_string), ''), 'upper') + timedelta(days=1)
            self.not_after = self.latest
        elif len(dates) == 2:
            self.not_before = self._parse_date(dates[0], 'lower')
            self.not_after = self._parse_date(dates[1], 'upper')
        else:
            self.not_before = self._parse_date(dates[0], 'lower')
            self.not_after = self._parse_date(dates[0], 'upper')

    def initialize_patterns(self):
        prefix_pipe_string = '|'.join(str(_(prefix)) for prefix in PERIOD_CODES)
        month_pipe_string = '|'.join(str(_(month)) for month in MONTHS)
        decade_suffix = _('ies')
        century_suffix = '|'.join([str(_('century')) + '.?', str(_('ct')) + '.?'])

        self.unknown_decade_pattern = re.compile(r'^\d{0,2}.?\d{0,2}.?\d{2}\?\?$', re.IGNORECASE)
        self.month_pattern = re.compile(rf'^({prefix_pipe_string})\s+({month_pipe_string})\s+(\d{{4}})$', re.IGNORECASE)
        self.year_pattern = re.compile(rf'^({prefix_pipe_string})\s+(\d{{4}})(/\d{{2}})?$', re.IGNORECASE)
        self.decade_pattern = re.compile(rf'^({prefix_pipe_string + "|"})\s*(\d{{3}}0){decade_suffix}', re.IGNORECASE)
        self.century_pattern = re.compile(rf'^({prefix_pipe_string + "|"})\s*(\d{{2}}).?\s*({century_suffix})$', re.IGNORECASE)

        self.earliest = date(
                settings.EDWOCA_FIXED_DATES['birth']['year'],
                settings.EDWOCA_FIXED_DATES['birth']['month'],
                settings.EDWOCA_FIXED_DATES['birth']['day'],
            )
        self.latest = date(
                settings.EDWOCA_FIXED_DATES['death']['year'],
                settings.EDWOCA_FIXED_DATES['death']['month'],
                settings.EDWOCA_FIXED_DATES['death']['day'],
            )

        self.without_date_strings = [ _('without date'), _('without year') ]

    def _parse_date(self, date_string, bound):

        for without_date_string in self.without_date_strings:
            if str(without_date_string) in date_string:
                if bound == 'upper':
                    return self.latest
                return self.earliest

        month_match = self.month_pattern.match(date_string)

        if month_match:
            year = int(month_match.group(3))
            month = MONTHS[resolve_month(month_match.group(2))]
            prefix = resolve_period(month_match.group(1))
            if bound == 'lower':
                day = PERIOD_CODES[prefix]['month']['lower']['day']
            else:
                if PERIOD_CODES[prefix]['month']['upper']['day'] == 'max':
                    day = monthrange(year, month)[1]
                else:
                    day = PERIOD_CODES[prefix]['month']['upper']['day']
            return date(year, month, day)

        year_match = self.year_pattern.match(date_string)

        if year_match:
            year = int(year_match.group(2))
            prefix = resolve_period(year_match.group(1))
            if bound == 'lower':
                day = PERIOD_CODES[prefix]['year']['lower']['day']
                month = PERIOD_CODES[prefix]['year']['lower']['month']
                year = year + PERIOD_CODES[prefix]['year']['lower']['year']
            else:
                day = PERIOD_CODES[prefix]['year']['upper']['day']
                month = PERIOD_CODES[prefix]['year']['upper']['month']
                year = year + PERIOD_CODES[prefix]['year']['upper']['year']
                if day > monthrange(year, month)[1]:
                    day = monthrange(year, month)[1]
            return date(year, month, day)

        unknown_decade_match = self.unknown_decade_pattern.match(date_string)

        if unknown_decade_match:
            if bound == 'upper':
                return self.latest
            return self.earliest

        decade_match = self.decade_pattern.match(date_string)

        if decade_match:
            year = int(decade_match.group(2))
            if decade_match.group(1):
                prefix = resolve_period(decade_match.group(1))
                if bound=='lower':
                    day = PERIOD_CODES[prefix]['decade']['lower']['day']
                    month = PERIOD_CODES[prefix]['decade']['lower']['month']
                    year = year + PERIOD_CODES[prefix]['decade']['lower']['year']
                else:
                    day = PERIOD_CODES[prefix]['decade']['upper']['day']
                    month = PERIOD_CODES[prefix]['decade']['upper']['month']
                    year = year + PERIOD_CODES[prefix]['decade']['upper']['year']
            else:
                if bound=='lower':
                    day = 1
                    month = 1
                    year = year
                else:
                    day = 31
                    month = 12
                    year = year + 9
            return date(year, month, day)

        century_match = self.century_pattern.match(date_string)

        if century_match:
            year = int(century_match.group(2)) * 100 - 100
            if century_match.group(1):
                prefix = resolve_period(century_match.group(1))
                if bound=='lower':
                    day = PERIOD_CODES[prefix]['century']['lower']['day']
                    month = PERIOD_CODES[prefix]['century']['lower']['month']
                    year = year + PERIOD_CODES[prefix]['century']['lower']['year']
                else:
                    day = PERIOD_CODES[prefix]['century']['upper']['day']
                    month = PERIOD_CODES[prefix]['century']['upper']['month']
                    year = year + PERIOD_CODES[prefix]['century']['upper']['year']
            else:
                if bound=='lower':
                    day = 1
                    month = 1
                    year = year
                else:
                    day = 31
                    month = 12
                    year = year + 9

            exact_date = date(year, month, day)
            if exact_date < self.earliest:
                return self.earliest
            if exact_date > self.latest:
                return self.latest

            return date(year, month, day)

        date_parts = [s.strip() for s in date_string.split('.')]
        if len(date_parts) == 3:
            day = self._parse_date_part(date_parts[0], bound, 'day')
            month = self._parse_date_part(date_parts[1], bound, 'month')
            if month > 12:
                month = 12
            year = self._parse_date_part(date_parts[2], bound, 'year')
            if day > monthrange(year, month)[1]:
                day = monthrange(year, month)[1]
        if len(date_parts) == 2:
            month = self._parse_date_part(date_parts[0], bound, 'month')
            if month > 12:
                month = 12
            year = self._parse_date_part(date_parts[1], bound, 'year')
            if bound == 'lower':
                day = 1
            else:
                day = monthrange(year, month)[1]
        if len(date_parts) == 1:
            year = self._parse_date_part(date_parts[0], bound, 'year')
            if bound == 'lower':
                month = 1
                day = 1
            else:
                month = 12
                day = monthrange(year, month)[1]

        return date(year, month, day)

    def _parse_date_part(self, date_part_string, bound, date_part):
        date_part_chars = [ char for char in date_part_string ]
        century = ''
        first_char = ''
        second_char = ''

        if len(date_part_chars) == 4:
            if '?' in date_part_string[:2]:
                century = '18'
            else:
                century = date_part_string[:2]
            first_char = date_part_chars[2]
            second_char = date_part_chars[3]
        elif len(date_part_chars) == 2:
            first_char = date_part_chars[0]
            second_char = date_part_chars[1]
        else:
            first_char = date_part_chars[0]

        if first_char + second_char == '??' or first_char + second_char == '?':
            if bound == 'lower':
                return 1
            if bound == 'upper':
                if date_part == 'day':
                    return 31
                return 12

        if first_char == '?':
            if bound == 'lower':
                if second_char and date_part != 'day':
                    first_part = '0'
                if second_char > '0':
                    first_part = '0'
                else:
                    first_part = '1'
            else:
                first_part = '9'
                if date_part == 'day':
                    if second_char < '2':
                        first_part = '3'
                    else:
                        first_part = '2'
                if date_part == 'month':
                    if second_char < '3':
                        first_part = '1'
                    else:
                        first_part = '0'
            if bound == 'upper':
                if date_part == 'day':
                    first_part = '3'
                    if second_char > '1':
                        first_part = '2'
        else:
            first_part = first_char

        if second_char:
            if second_char == '?':
                if bound == 'lower':
                    if date_part == 'month' and first_char == '0':
                        return 1
                    second_part = '0'
                if bound == 'upper':
                    second_part = '9'
                    if date_part == 'month' and first_part == '1':
                        second_part = '2'
            else:
                second_part = second_char
        else:
            second_part = first_part
            first_part = '0'

        return int(century + first_part + second_part)

    @staticmethod
    def parse_date_with_fallback(datestr: str, fallback_month=1, fallback_day=1):
        """
        Versucht, ein Datum zu parsen. Falls nur das Jahr vorhanden ist, wird ein
        Platzhalterdatum wie 1921-01-01 zurückgegeben.
        """
        try:
            return datetime.strptime(datestr, "%d.%m.%Y").date()
        except ValueError:
            match = re.search(r"\d{4}", datestr)
            if match:
                year = int(match.group())
                return date(year, fallback_month, fallback_day)
        return None

    @staticmethod
    def create_single_period_from_json(json_data):
        est_raw = json_data.get("dateOfEstablishment", [])
        term_raw = json_data.get("dateOfTermination", [])

        # Alle parsebaren Daten mit Fallback holen
        est_dates = [(d, Period.parse_date_with_fallback(d)) for d in est_raw]
        term_dates = [(d, Period.parse_date_with_fallback(d)) for d in term_raw]

        # Nur gültige parsed dates extrahieren
        parsed_est_dates = [d for _, d in est_dates if d]
        parsed_term_dates = [d for _, d in term_dates if d]

        # Früheste Gründung, spätestes Ende bestimmen
        not_before = min(parsed_est_dates) if parsed_est_dates else None
        not_after = max(parsed_term_dates) if parsed_term_dates else None

        # Anzeigeformat: TT.MM.JJJJ - TT.MM.JJJJ
        if not_before and not_after:
            display = f"{not_before.strftime('%d.%m.%Y')} – {not_after.strftime('%d.%m.%Y')}"
        elif not_before:
            display = f"ab {not_before.strftime('%d.%m.%Y')}"
        elif not_after:
            display = f"bis {not_after.strftime('%d.%m.%Y')}"
        else:
            display = "unbekannter Zeitraum"

        return Period.objects.create(
            not_before=not_before,
            not_after=not_after,
            display=display
        )

    def parse(string):
        components = split(r'-|–|\$|\|', string)
        is_range = True if len(components) > 5 else False

        not_before = date(
                settings.EDWOCA_FIXED_DATES['birth']['year'],
                settings.EDWOCA_FIXED_DATES['birth']['month'],
                settings.EDWOCA_FIXED_DATES['birth']['day'],
            )
        not_after = date(
                settings.EDWOCA_FIXED_DATES['death']['year'],
                settings.EDWOCA_FIXED_DATES['death']['month'],
                settings.EDWOCA_FIXED_DATES['death']['day'],
            )

        not_before_year = components[0].strip()

        if len(components) > 1:
            not_before_month = components[1].strip()
        else:
            not_before_month = 'xx'

        if len(components) > 2:
            not_before_day = components[2].strip()
        else:
            not_before_day = 'xx'

        if not_before_year.isnumeric():
            not_before = not_before.replace(year = int(not_before_year))
            if not is_range:
                not_after = not_after.replace(year = int(not_before.year))
            if not_before_month.isnumeric():
                not_before = not_before.replace(day = 1, month = int(not_before_month))
                if not is_range:
                    not_after = not_after.replace(day = 1, month = int(not_before_month))
                if not_before_day.isnumeric():
                    not_before = not_before.replace(day = int(not_before_day))
                    if not is_range:
                        not_after = not_after.replace(day = int(not_before_day))
                else:
                    not_before = not_before.replace(day = 1)
                    if not is_range:
                        not_after = not_after.replace(day = monthrange(int(not_before_year), int(not_before_month))[1])
            else:
                not_before = not_before.replace(month = 1)
                not_before = not_before.replace(day = 1)
                if not is_range:
                    not_after = not_after.replace(month = 12)

        if is_range:
            not_after_year = components[3].strip()
            not_after_month = components[4].strip()
            not_after_day = components[5].strip()

            if not_after_year.isnumeric():
                not_after = not_after.replace(year = int(not_after_year))
                if not_after_month.isnumeric():
                    not_after = not_after.replace(day = 1, month = int(not_after_month))
                    if not_after_day.isnumeric():
                        not_after = not_after.replace(day = int(not_after_day))
                    else:
                        not_after = not_after.replace(day = monthrange(int(not_after_year), int(not_after_month))[1])
                else:
                    not_after = not_after.replace(month = 12)

        if is_range:
            if '$' in string or '|' in string:
                display = f'{not_before_day}.{not_before_month}.{not_before_year}, {not_after_day}.{not_after_month}.{not_after_year}'
            else:
                display = f'{not_before_day}.{not_before_month}.{not_before_year}–{not_after_day}.{not_after_month}.{not_after_year}'
        else:
            display = f'{not_before_day}.{not_before_month}.{not_before_year}'

        if not_before > not_after:
            not_before, not_after = not_after, not_before

        return Period.objects.create(
                not_before = not_before,
                not_after = not_after,
                display = display
            )

