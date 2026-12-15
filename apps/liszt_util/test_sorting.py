from django.test import TestCase

from edwoca.models import Expression, Work
from dmrism.models import Item, Manifestation
from liszt_util.tools import swap_order


class SortableAssignmentTest(TestCase):

    def test_new_objects_get_incrementing_order_index_within_group(self):
        first_manifestation = Manifestation.objects.create()
        second_manifestation = Manifestation.objects.create()

        first = Item.objects.create(manifestation=first_manifestation)
        second = Item.objects.create(manifestation=first_manifestation)
        third = Item.objects.create(manifestation=first_manifestation)
        other = Item.objects.create(manifestation=second_manifestation)

        self.assertEqual(
            [first.order_index, second.order_index, third.order_index],
            [0, 1, 2],
        )
        self.assertEqual(other.order_index, 0)


class SwapOrderTest(TestCase):

    def setUp(self):
        self.manifestation = Manifestation.objects.create()
        self.first = Item.objects.create(manifestation=self.manifestation)
        self.second = Item.objects.create(manifestation=self.manifestation)
        self.third = Item.objects.create(manifestation=self.manifestation)

    def refresh(self):
        for item in [self.first, self.second, self.third]:
            item.refresh_from_db()

    def test_swap_down_moves_item_past_next_neighbour(self):
        self.assertTrue(swap_order(self.first, 'down'))
        self.refresh()

        self.assertEqual(self.second.order_index, 0)
        self.assertEqual(self.first.order_index, 1)
        self.assertEqual(self.third.order_index, 2)

    def test_swap_up_moves_item_past_previous_neighbour(self):
        self.assertTrue(swap_order(self.third, 'up'))
        self.refresh()

        self.assertEqual(self.first.order_index, 0)
        self.assertEqual(self.third.order_index, 1)
        self.assertEqual(self.second.order_index, 2)

    def test_swap_up_at_first_position_is_noop(self):
        self.assertFalse(swap_order(self.first, 'up'))
        self.refresh()

        self.assertEqual(
            [self.first.order_index, self.second.order_index, self.third.order_index],
            [0, 1, 2],
        )

    def test_swap_down_at_last_position_is_noop(self):
        self.assertFalse(swap_order(self.third, 'down'))
        self.refresh()

        self.assertEqual(
            [self.first.order_index, self.second.order_index, self.third.order_index],
            [0, 1, 2],
        )

    def test_unknown_direction_is_noop(self):
        self.assertFalse(swap_order(self.first, 'left'))
        self.refresh()

        self.assertEqual(
            [self.first.order_index, self.second.order_index, self.third.order_index],
            [0, 1, 2],
        )

    def test_swap_does_not_cross_group_boundaries(self):
        other_manifestation = Manifestation.objects.create()
        other = Item.objects.create(manifestation=other_manifestation)
        other_second = Item.objects.create(manifestation=other_manifestation)

        self.assertTrue(swap_order(other, 'down'))
        self.assertFalse(swap_order(other, 'up'))
        self.refresh()

        other.refresh_from_db()
        other_second.refresh_from_db()
        self.assertEqual(other.order_index, 1)
        self.assertEqual(other_second.order_index, 0)
        self.assertEqual(
            [self.first.order_index, self.second.order_index, self.third.order_index],
            [0, 1, 2],
        )

    def test_swap_works_for_expressions_within_work(self):
        work = Work.objects.create()
        other_work = Work.objects.create()
        first_expression = Expression.objects.create(work=work)
        second_expression = Expression.objects.create(work=work)
        other_expression = Expression.objects.create(work=other_work)

        self.assertTrue(swap_order(first_expression, 'down'))
        first_expression.refresh_from_db()
        second_expression.refresh_from_db()
        other_expression.refresh_from_db()

        self.assertEqual(first_expression.order_index, 1)
        self.assertEqual(second_expression.order_index, 0)
        self.assertEqual(other_expression.order_index, 0)

    def test_non_sortable_model_returns_false(self):
        self.assertFalse(swap_order(Work.objects.create(), 'up'))


class CloseGapOnDeleteTest(TestCase):

    def test_deleting_item_closes_gap_within_group(self):
        manifestation = Manifestation.objects.create()
        first = Item.objects.create(manifestation=manifestation)
        middle = Item.objects.create(manifestation=manifestation)
        last = Item.objects.create(manifestation=manifestation)

        middle.delete()

        first.refresh_from_db()
        last.refresh_from_db()
        self.assertEqual(first.order_index, 0)
        self.assertEqual(last.order_index, 1)

    def test_deleting_item_does_not_affect_other_groups(self):
        manifestation = Manifestation.objects.create()
        other_manifestation = Manifestation.objects.create()
        Item.objects.create(manifestation=manifestation)
        deleted = Item.objects.create(manifestation=manifestation)
        Item.objects.create(manifestation=manifestation)
        other_first = Item.objects.create(manifestation=other_manifestation)
        other_second = Item.objects.create(manifestation=other_manifestation)

        deleted.delete()

        other_first.refresh_from_db()
        other_second.refresh_from_db()
        self.assertEqual(other_first.order_index, 0)
        self.assertEqual(other_second.order_index, 1)

    def test_deleting_expression_closes_gap_within_work(self):
        work = Work.objects.create()
        other_work = Work.objects.create()
        first = Expression.objects.create(work=work)
        middle = Expression.objects.create(work=work)
        last = Expression.objects.create(work=work)
        other = Expression.objects.create(work=other_work)

        middle.delete()

        first.refresh_from_db()
        last.refresh_from_db()
        other.refresh_from_db()
        self.assertEqual(first.order_index, 0)
        self.assertEqual(last.order_index, 1)
        self.assertEqual(other.order_index, 0)
