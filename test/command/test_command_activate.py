from datetime import date, datetime
from unittest import TestCase
from unittest.mock import Mock, patch

from busy import BusyApp
from busy.command.activate_command import ActivateCommand
from busy.model.collection.plan_collection import PlanCollection
from busy.model.collection.todo_collection import TodoCollection
from busy.model.item import Item
from busy.test_case import BusyTestCase


class TestCommandActivate(BusyTestCase):

    def test_activate(self):
        o = TodoCollection([Item.from_markup('a'), Item.from_markup('b')])
        p = PlanCollection([
            Item.from_markup('c', state='plan', plan_date=date(2023, 6, 7)),
            Item.from_markup('d', state='plan', plan_date=date(2023, 6, 8))])
        a = Mock()
        a.storage = self.mock_storage(o, p)
        c = ActivateCommand(a, yes=True, queue_name='r')
        with patch('busy.util.date_util.today', lambda: date(2023, 6, 7)):
            c.prepare()
            c.execute()
        self.assertEqual([str(x) for x in o], ['a', 'b', 'c'])
        self.assertEqual([str(x) for x in p], ['d'])
        self.assertTrue(o.changed)
        self.assertTrue(p.changed)
        self.assertEqual(c.status, "a")

    def test_filter(self):
        o = TodoCollection([Item.from_markup('a')])
        p = PlanCollection([
            Item.from_markup('c', state='plan', plan_date=date(2023, 6, 7)),
            Item.from_markup('d', state='plan', plan_date=date(2023, 6, 8)),
            Item.from_markup('e', state='plan', plan_date=date(2023, 6, 8))])
        a = Mock()
        a.storage = self.mock_storage(o, p)
        c = ActivateCommand(a, yes=True, filter=[1, '3'], queue_name='s')
        with patch('busy.util.date_util.today', lambda: date(2023, 6, 7)):
            c.prepare()
            c.execute()
        self.assertEqual([str(x) for x in o], ['a', 'c', 'e'])
        self.assertEqual([str(x) for x in p], ['d'])
        self.assertTrue(o.changed)
        self.assertTrue(p.changed)
        self.assertEqual(c.status, "a")

    def test_none(self):
        o = TodoCollection([Item.from_markup('a')])
        p = PlanCollection([Item.from_markup('c', state='plan',
                                             plan_date=date(2023, 6, 9)),
                            Item.from_markup('e', state='plan',
                                             plan_date=date(2023, 6, 8))])
        a = Mock()
        # a = BusyApp()
        a.storage = self.mock_storage(o, p)
        c = ActivateCommand(a, queue_name='n', yes=True)
        with self.patchday(2023, 6, 7):
            c.prepare()
            c.execute()
        self.assertEqual([str(x) for x in o], ['a'])
        self.assertEqual([str(x) for x in p], ['c', 'e'])
        self.assertEqual(c.status, "a")

    def test_unchanged_top_keeps_timing(self):
        o = TodoCollection([Item.from_markup('a !e5 !s202306070900'),
                            Item.from_markup('b')])
        p = PlanCollection([
            Item.from_markup('c', state='plan', plan_date=date(2023, 6, 7))])
        a = Mock()
        a.storage = self.mock_storage(o, p)
        c = ActivateCommand(a, yes=True, queue_name='tasks')
        with self.patchday(2023, 6, 7), self.patchtime(2023, 6, 7, 9, 30):
            c.prepare()
            c.execute()
        self.assertEqual([x.base for x in o], ['a', 'b', 'c'])
        self.assertEqual(o[0].elapsed_minutes, 5)
        self.assertEqual(o[0].start_time, datetime(2023, 6, 7, 9, 0))
        self.assertEqual(c.status, 'a')

    def test_unchanged_top_without_start_time(self):
        o = TodoCollection([Item.from_markup('a !e5')])
        p = PlanCollection([
            Item.from_markup('c', state='plan', plan_date=date(2023, 6, 7))])
        a = Mock()
        a.storage = self.mock_storage(o, p)
        c = ActivateCommand(a, yes=True, queue_name='tasks')
        with self.patchday(2023, 6, 7), self.patchtime(2023, 6, 7, 9, 30):
            c.prepare()
            c.execute()
        self.assertEqual(o[0].elapsed_minutes, 5)
        self.assertIsNone(o[0].start_time)

    def test_new_top_starts_timer(self):
        o = TodoCollection([])
        p = PlanCollection([
            Item.from_markup('c', state='plan', plan_date=date(2023, 6, 7)),
            Item.from_markup('d', state='plan', plan_date=date(2023, 6, 7))])
        a = Mock()
        a.storage = self.mock_storage(o, p)
        c = ActivateCommand(a, yes=True, queue_name='tasks')
        with self.patchday(2023, 6, 7), self.patchtime(2023, 6, 7, 9, 30):
            c.prepare()
            c.execute()
        self.assertEqual([x.base for x in o], ['c', 'd'])
        self.assertEqual(o[0].start_time, datetime(2023, 6, 7, 9, 30))
        self.assertEqual(o[0].elapsed_minutes, 0)
        self.assertIsNone(o[1].start_time)
        self.assertTrue(o.changed)
