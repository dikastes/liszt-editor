from django.test import TestCase
from django.urls import reverse
from dmad_on_django.models import Place
from dmrism.models import ItemPlace, ManifestationPlace
from ..models import (
    Manifestation,
    Item,
)


class HistoryRemovePlaceTest(TestCase):

    def test_item_history_removes_place(self):
        manifestation = Manifestation.objects.create(is_singleton=True)
        item = Item.objects.create(manifestation=manifestation)
        place = Place.objects.create()
        place_relation = ItemPlace.objects.create(item=item, place=place)

        url = reverse('edwoca:item_history', kwargs={'pk': item.pk})
        response = self.client.post(url, {'remove-place': place_relation.pk})

        self.assertRedirects(response, url)
        self.assertFalse(ItemPlace.objects.filter(pk=place_relation.pk).exists())

    def test_manifestation_history_removes_place(self):
        manifestation = Manifestation.objects.create()
        place = Place.objects.create()
        place_relation = ManifestationPlace.objects.create(manifestation=manifestation, place=place)

        url = reverse('edwoca:manifestation_history', kwargs={'pk': manifestation.pk})
        response = self.client.post(url, {'remove-place': place_relation.pk})

        self.assertRedirects(response, url)
        self.assertFalse(ManifestationPlace.objects.filter(pk=place_relation.pk).exists())
