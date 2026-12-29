from datetime import date, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch

from busy import BusyApp
from busy.command.add_command import AddCommand
from busy.error import BusyError
from busy.model.collection.done_collection import DoneCollection
from busy.model.collection.plan_collection import PlanCollection
from busy.model.collection.todo_collection import TodoCollection
from busy.model.item import Item
from busy.test_case import BusyTestCase
from busy.util import date_util

# Simple example of how to test command class behaviour directly without having
# to actually parse arguments: Mock the app operations.


class TestCommandAdd(BusyTestCase):

    def test_add(self):
        a = Mock()
        a.storage.get_collection.return_value \
            = o = TodoCollection([Item.from_markup('#a')])
        c = AddCommand(a, markup="jf")
        c.prepare()
        c.execute()
        self.assertEqual([str(x) for x in o], ['#a', 'jf'])
        self.assertTrue(o.changed)

    def test_add_omitted_markup(self):
        o = TodoCollection([Item.from_markup('#a')])
        a = BusyApp()
        a.storage = self.mock_storage(o, PlanCollection(), DoneCollection())
        with self.patchout(), self.patcherr() as e, self.patch_terminal(), \
                self.patch_ttyin('f\n'):
            a.parse_run('add')
        self.assertIn('Item: ', e.getvalue())
        self.assertEqual([str(x) for x in o], ['#a', 'f'])
        self.assertTrue(o.changed)

    def test_add_omitted_markup_without_terminal(self):
        o = TodoCollection([Item.from_markup('#a')])
        a = BusyApp()
        a.storage = self.mock_storage(o, PlanCollection(), DoneCollection())
        with self.patchout(), self.patcherr() as e:
            status = a.parse_run('add')
        self.assertEqual(status, 2)
        self.assertIn('missing markup: Item', e.getvalue())
        self.assertEqual([str(x) for x in o], ['#a'])
        self.assertFalse(o.changed)
        a.storage.save.assert_not_called()

    def test_from_app(self):
        tc = TodoCollection()
        pc = PlanCollection()
        dc = DoneCollection()
        a = BusyApp()
        a.storage = self.mock_storage(tc, pc, dc)
        with \
                self.patchout() as o, self.patcherr() as e, \
                self.patch_ttyin(''):
            a.parse_run('add', 'this')
        self.assertIn('this', tc[-1].markup)

    def test_add_with_when(self):
        tc = TodoCollection([Item.from_markup('#a')])
        pc = PlanCollection()
        a = Mock()
        a.storage.get_collection.side_effect = \
            lambda queue, state: tc if state == 'todo' else pc

        tomorrow = date_util.relative_date('tomorrow')
        c = AddCommand(a, markup="new task", when="tomorrow")
        c.prepare()
        c.execute()

        # Verify item was not added to todo collection
        self.assertEqual([str(x) for x in tc], ['#a'])

        # Verify item was added to plan collection with correct date
        self.assertEqual(len(pc), 1)
        self.assertEqual(pc[0].markup, "new task")
        self.assertEqual(pc[0].plan_date, tomorrow)
        self.assertEqual(pc[0].state, "plan")

    def test_add_with_invalid_when(self):
        tc = TodoCollection([Item.from_markup('#a')])
        pc = PlanCollection()
        a = Mock()
        a.storage.get_collection.side_effect = \
            lambda queue, state: tc if state == 'todo' else pc

        c = AddCommand(a, markup="new task", when="invalid_date")
        with self.assertRaises(BusyError) as e:
            c.prepare()
            c.execute()
        self.assertIn('invalid_date', str(e.exception))

        # Nothing added to either collection, and nothing saved
        self.assertEqual([str(x) for x in tc], ['#a'])
        self.assertEqual(len(pc), 0)
        a.storage.save.assert_not_called()

    def test_add_with_invalid_when_exits_nonzero(self):
        with TemporaryDirectory() as t:
            config = Path(t) / 'busy.yml'
            config.write_text(f"busy:\n  storage:\n    directory: {t}\n")
            with self.patchout(), self.patcherr() as e:
                with self.assertRaises(SystemExit) as x:
                    BusyApp.start('--config', str(config), 'add',
                                  '--when', 'invalid_date', 'new task')
            self.assertEqual(x.exception.code, 1)
            self.assertIn("Invalid time 'invalid_date'", e.getvalue())
            self.assertFalse((Path(t) / 'tasks.todo.psv').exists())
            self.assertFalse((Path(t) / 'tasks.plan.psv').exists())

    def test_add_with_when_keeps_timing(self):
        o = TodoCollection([Item.from_markup('a !e5 !s202306070900'),
                            Item.from_markup('b')])
        p = PlanCollection()
        a = Mock()
        a.storage = self.mock_storage(o, p)
        c = AddCommand(a, markup='new', when='tomorrow', queue_name='tasks')
        with self.patchday(2023, 6, 7), self.patchtime(2023, 6, 7, 9, 30):
            c.prepare()
            c.execute()
        self.assertEqual(o[0].elapsed_minutes, 5)
        self.assertEqual(o[0].start_time, datetime(2023, 6, 7, 9, 0))
        self.assertFalse(o.changed)
        self.assertEqual([x.base for x in o], ['a', 'b'])
        self.assertEqual([x.base for x in p], ['new'])
        self.assertEqual(p[0].plan_date, date(2023, 6, 8))
        self.assertTrue(p.changed)

    def test_add_with_when_keeps_timing_without_start_time(self):
        o = TodoCollection([Item.from_markup('a !e5')])
        p = PlanCollection()
        a = Mock()
        a.storage = self.mock_storage(o, p)
        c = AddCommand(a, markup='new', when='tomorrow', queue_name='tasks')
        with self.patchday(2023, 6, 7), self.patchtime(2023, 6, 7, 9, 30):
            c.prepare()
            c.execute()
        self.assertEqual(o[0].elapsed_minutes, 5)
        self.assertIsNone(o[0].start_time)
        self.assertFalse(o.changed)

    def test_add_without_when_restarts_timer(self):
        o = TodoCollection([Item.from_markup('a !e5 !s202306070900')])
        p = PlanCollection()
        a = Mock()
        a.storage = self.mock_storage(o, p)
        c = AddCommand(a, markup='new', queue_name='tasks')
        with self.patchday(2023, 6, 7), self.patchtime(2023, 6, 7, 9, 30):
            c.prepare()
            c.execute()
        self.assertEqual([x.base for x in o], ['a', 'new'])
        self.assertEqual(o[0].elapsed_minutes, 35)
        self.assertEqual(o[0].start_time, datetime(2023, 6, 7, 9, 30))
        self.assertTrue(o.changed)

    def test_add_with_when_from_app_keeps_timing(self):
        tc = TodoCollection([Item.from_markup('a !e5 !s202306070900')])
        pc = PlanCollection()
        dc = DoneCollection()
        a = BusyApp()
        a.storage = self.mock_storage(tc, pc, dc)
        with self.patchday(2023, 6, 7), self.patchtime(2023, 6, 7, 9, 30), \
                self.patchout(), self.patcherr():
            a.parse_run('add', '--when', 'tomorrow', 'new')
        self.assertEqual(tc[0].elapsed_minutes, 5)
        self.assertEqual(tc[0].start_time, datetime(2023, 6, 7, 9, 0))
        self.assertFalse(tc.changed)
        self.assertEqual([x.base for x in pc], ['new'])
