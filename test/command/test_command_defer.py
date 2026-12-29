from datetime import date

from unittest import TestCase
from unittest.mock import Mock, patch

from busy import BusyApp
from busy.command.defer_command import DeferCommand
from busy.error import BusyError
from busy.model.collection.plan_collection import PlanCollection
from busy.model.collection.todo_collection import TodoCollection
from busy.model.item import Item
from busy.test_case import BusyTestCase


class TestCommandDefer(BusyTestCase):

    def test_defer(self):
        o = TodoCollection([Item.from_markup('a'), Item.from_markup('b')])
        p = PlanCollection([
            Item.from_markup('c', state='plan', plan_date=date(2023, 6, 7)),
            Item.from_markup('d', state='plan', plan_date=date(2023, 6, 7))])
        a = Mock()
        a.storage = self.mock_storage(o, p)
        c = DeferCommand(a, when='tomorrow', yes=True)
        with patch('busy.util.date_util.today', lambda: date(2019, 2, 11)):
            c.prepare()
            c.execute()
        self.assertEqual([str(x) for x in o], ['b'])
        self.assertEqual([str(x) for x in p], ['c', 'd', 'a'])
        self.assertTrue(o.changed)
        self.assertTrue(p.changed)
        self.assertEqual(c.status, "b")

    def test_defer_respond_nothing(self):
        """Conform defer command doesn't fail if nothing to defer"""
        o = TodoCollection()
        p = PlanCollection([
            Item.from_markup('c', state='plan', plan_date=date(2023, 6, 7)),
            Item.from_markup('d', state='plan', plan_date=date(2023, 6, 7))])
        a = Mock()
        a.storage = self.mock_storage(o, p)
        c = DeferCommand(a)
        c.yes = True
        with patch('busy.util.date_util.today', lambda: date(2019, 2, 11)):
            c.prepare()
            c.execute()
        self.assertEqual(len(o), 0)
        self.assertEqual([str(x) for x in p], ['c', 'd'])
        self.assertFalse(o.changed)
        self.assertFalse(p.changed)
        self.assertEqual(c.status, "")

    def collections(self, *markups):
        o = TodoCollection([Item.from_markup(m) for m in markups])
        p = PlanCollection([
            Item.from_markup('c', state='plan', plan_date=date(2023, 6, 7))])
        return o, p

    def test_prepare_confirms(self):
        o, p = self.collections('a', 'b')
        s = Mock()
        s.storage = self.mock_storage(o, p)
        c = DeferCommand(s, when='tomorrow')
        with patch('busy.util.date_util.today', lambda: date(2023, 4, 30)):
            c.prepare()
        self.assertEqual(c.issues, [
            {'input': None, 'problem': 'confirm',
             'message': 'Defer 1 item to 2023-05-01?', 'preview': 'a'}])

    def test_prepare_needs_when(self):
        o, p = self.collections('a', 'b')
        s = Mock()
        s.storage = self.mock_storage(o, p)
        c = DeferCommand(s)
        with patch('busy.util.date_util.today', lambda: date(2019, 2, 11)):
            c.prepare()
        self.assertEqual(c.issues, [
            {'input': 'when', 'problem': 'missing', 'message': 'When',
             'default': 'tomorrow'}])

    def test_prepare_invalid_when(self):
        o, p = self.collections('a', 'b')
        s = Mock()
        s.storage = self.mock_storage(o, p)
        c = DeferCommand(s, when='nope')
        c.prepare()
        self.assertEqual(c.issues[0]['problem'], 'invalid')
        self.assertEqual(c.issues[0]['message'], "Invalid time 'nope'")

    def test_prepare_uses_repeat(self):
        o, p = self.collections('a > repeat tomorrow', 'b')
        s = Mock()
        s.storage = self.mock_storage(o, p)
        c = DeferCommand(s)
        with patch('busy.util.date_util.today', lambda: date(2023, 4, 30)):
            c.prepare()
        self.assertEqual(c.issues[0]['message'],
                         'Defer 1 item to 2023-05-01?')

    def test_prepare_different_repeats(self):
        o, p = self.collections('a > repeat tomorrow', 'b > repeat 2d')
        s = Mock()
        s.storage = self.mock_storage(o, p)
        c = DeferCommand(s, filter=['1-2'])
        with self.assertRaises(BusyError):
            c.prepare()

    def test_defer_from_app(self):
        o, p = self.collections('a', 'b')
        a = BusyApp()
        a.storage = self.mock_storage(o, p)
        with patch('busy.util.date_util.today', lambda: date(2023, 4, 30)), \
                self.patchout(), self.patcherr():
            a.parse_run('defer', '--when', 'tomorrow', '--yes')
        self.assertEqual([str(x) for x in o], ['b'])
        self.assertEqual(p[-1].plan_date, date(2023, 5, 1))
