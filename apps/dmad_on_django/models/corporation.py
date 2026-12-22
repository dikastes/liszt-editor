from django.db import models
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from django.utils.dateformat import format
from json import dumps, loads
import requests

from liszt_util.tools import get_model_link

from .base import Status, Language, max_trials, DisplayableModel, GNDSubjectCategory
from .place import Place
from .geographicareacodes import CorporationGeographicAreaCode
from .subjectterm import SubjectTerm
from .period import Period
from slub_pylobid.pylobid import PyLobidOrg, GNDAPIError

class CorporationName(models.Model):
    name = models.CharField(max_length=50)
    language = models.CharField(
        max_length=15,
        choices=Language,
        default=Language['DE'],
        null=True
    )
    corporation = models.ForeignKey(
        'Corporation',
        on_delete=models.CASCADE,
        related_name='names',
        null=True
    )
    status = models.CharField(
        max_length=1,
        choices=Status,
        default=Status.PRIMARY,
        null=True
    )

    @staticmethod
    def create_from_string(string, status, corporation):
        name = CorporationName()
        name.status = status
        name.corporation = corporation
        name.name = string
        return name

    def __str__(self):
        return self.name


class Corporation(DisplayableModel):

    # broaderTermInstantial -> bisher nur für Verlage überprüft
    category = models.ManyToManyField(SubjectTerm)

    # placeOfBusiness
    place = models.ManyToManyField(Place)

    # period not before: dateOfEstablishment,
    # period not after: dateOfTermination,
    # period display: something like 1880-1882
    period = models.OneToOneField(
        Period,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='corporations'
    )

    def get_search_placeholder():
        return _('search corporations')

    def get_absolute_url(self):
        return reverse('dmad_on_django:corporation_update', kwargs={'pk': self.id})


    def update_from_raw(self):

        pl_org = PyLobidOrg()
        pl_org.process_data(data=loads(self.raw_data))

        GNDSubjectCategory.create_or_link(self)
        self.geographic_area_codes.all().delete()
        CorporationGeographicAreaCode.create_geographic_area_codes(self)

        self.names.all().delete()

        pref_name = CorporationName.create_from_string(pl_org.pref_name, Status.PRIMARY, self)
        pref_name.save()

        for alt_name in pl_org.alt_names:
            name = CorporationName.create_from_string(alt_name,Status.ALTERNATIVE,self)
            name.save()

        self.place.all().delete()

        for pl in pl_org.located_in:
            p = Place.fetch_or_get(pl['id'])
            self.place.add(p)
            p.save()

        self.period = Period.create_single_period_from_json(json_data=loads(self.raw_data))

        if hasattr(pl_org, 'category'):
            for c in pl_org.category:

                cat = SubjectTerm.fetch_or_get(c['id'])
                self.category.add(cat)

        self.save()

    def fetch_raw(self):
        url = f"http://d-nb.info/gnd/{self.gnd_id}"
        last_error = None
        for _attempt in range(max_trials):
            try:
                pl_corporation = PyLobidOrg(url, fetch_related=False)
                break
            except GNDAPIError as exc:
                last_error = exc
        else:
            raise GNDAPIError(
                f'GND API error for {self.gnd_id} after {max_trials} trials'
            ) from last_error
        self.raw_data = dumps(pl_corporation.ent_dict)

    @staticmethod
    def fetch_or_get(gnd_id):
        shortened_gnd_id = gnd_id.replace('https://d-nb.info/gnd/', '')
        try:
            return Corporation.objects.get(gnd_id=shortened_gnd_id)
        except Corporation.DoesNotExist:
            corporation = Corporation.objects.create(gnd_id = shortened_gnd_id)
            corporation.gnd_id = shortened_gnd_id
            corporation.fetch_raw()
            corporation.update_from_raw()
            return corporation

    def get_designator(self):
        return self.get_default_name()

    def get_default_name(self):
        if self.names.count() > 0:
            return self.names.get(status=Status.PRIMARY).__str__()
        if self.interim_designator:
            return self.interim_designator
        return _('without name')

    def get_table(self):
        table = CorporationGeographicAreaCode.get_area_code_table(self.geographic_area_codes)

        for pl in self.place.all():
            table.append(("Wirkungsort", get_model_link(pl)))

        table += GNDSubjectCategory.get_subject_category_table(self)

        table.append(("Zeitraum", self.period))

        for c in self.category.all():
            table.append(("Kategorie", get_model_link(c)))

        return table

    @staticmethod
    def search(search_string):
        lobid_url = f"https://lobid.org/gnd/search?q={search_string}&filter=(type:Company OR type:CorporateBody)&size=5&format=json:suggest"
        lobid_response = requests.get(lobid_url)
        return lobid_response.json()

    def get_model(self):
        return self

    def get_overview_title(self):
        return "Angaben"

    def __str__(self):
        if self.period:
            if self.period.not_before:
                if self.period.not_after:
                    date_string = f'{format(self.period.not_before, 'Y')}-{format(self.period.not_after, 'Y')}'
                else:
                    date_string = format(self.period.not_before, 'Y')
            else:
                if self.period.not_after:
                    date_string = format(self.period.not_after, 'Y')
                else:
                    date_string = ''
        else:
            date_string = ''

        return f'{super().__str__()} {date_string}'
