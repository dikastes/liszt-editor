from datetime import datetime, UTC

from django.test import TestCase

from ..models import Person, PersonName, Status


class DisplayableQuerySetOrderingTest(TestCase):

    def setUp(self):
        self.zeta = Person.objects.create(interim_designator='ignored')
        PersonName.objects.create(
            person=self.zeta,
            first_name='Zoe',
            last_name='Zeta',
            status=Status.PRIMARY,
        )
        self.alpha = Person.objects.create(interim_designator='alpha')
        self.unnamed = Person.objects.create()

        Person.objects.filter(pk=self.zeta.pk).update(
            last_save=datetime(2024, 1, 1, tzinfo=UTC)
        )
        Person.objects.filter(pk=self.alpha.pk).update(
            last_save=datetime(2024, 2, 1, tzinfo=UTC)
        )
        Person.objects.filter(pk=self.unnamed.pk).update(
            last_save=datetime(2024, 3, 1, tzinfo=UTC)
        )

    def test_order_by_name_ascending_uses_primary_name_and_fallback(self):
        result = list(Person.objects.order_by_fields('name').values_list('pk', flat=True))

        self.assertEqual(result, [self.alpha.pk, self.zeta.pk, self.unnamed.pk])

    def test_order_by_name_descending(self):
        result = list(
            Person.objects.order_by_fields('name', descending=True)
            .values_list('pk', flat=True)
        )

        self.assertEqual(result, [self.unnamed.pk, self.zeta.pk, self.alpha.pk])

    def test_unknown_sort_key_falls_back_to_first_field(self):
        result = list(
            Person.objects.order_by_fields('does-not-exist')
            .values_list('pk', flat=True)
        )

        self.assertEqual(result, [self.alpha.pk, self.zeta.pk, self.unnamed.pk])

    def test_order_by_modified(self):
        result = list(
            Person.objects.order_by_fields('modified')
            .values_list('pk', flat=True)
        )
        descending = list(
            Person.objects.order_by_fields('modified', descending=True)
            .values_list('pk', flat=True)
        )

        self.assertEqual(result, [self.zeta.pk, self.alpha.pk, self.unnamed.pk])
        self.assertEqual(descending, [self.unnamed.pk, self.alpha.pk, self.zeta.pk])
