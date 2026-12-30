from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock

from wizlib.config_handler import ConfigHandler

from busy import BusyApp
from busy.command.queues_command import QueuesCommand
from busy.model.item import Item
from busy.storage.file_storage import FileStorage
from busy.test_case import BusyTestCase


class TestCommandQueues(BusyTestCase):

    def queues(self, directory):
        a = Mock()
        a.storage = FileStorage(directory)
        c = QueuesCommand(a)
        c.prepare()
        return c.execute()

    def app(self, directory):
        app = BusyApp()
        app.config = ConfigHandler(
            data={'busy': {'storage': {'directory': directory}}})
        return app

    def run_app(self, directory, *args):
        app = self.app(directory)
        with self.patchout() as o, self.patcherr():
            status = app.parse_run(*args)
        self.assertFalse(status)
        return o.getvalue().strip()

    def test_queues(self):
        with TemporaryDirectory() as t:
            with open(f'{t}/tasks.todo.psv', 'w') as f1:
                f1.writelines(s+'\n' for s in 'ab')
            with open(f'{t}/foo.plan.psv', 'w') as f2:
                f2.write('2024-02-11|c\n')
            with open(f'{t}/foo.done.psv', 'w') as f3:
                f3.write('2021-02-14|d\n')
            self.assertEqual(self.queues(t), 'foo\ntasks')

    def test_done_only_queue_left_out(self):
        with TemporaryDirectory() as t:
            Path(t, 'tasks.todo.psv').write_text('a\n')
            Path(t, 'old.done.psv').write_text('2021-02-14|d\n')
            self.assertEqual(self.queues(t), 'tasks')

    def test_empty_todo_file_left_out(self):
        with TemporaryDirectory() as t:
            Path(t, 'tasks.todo.psv').write_text('a\n')
            Path(t, 'empty.todo.psv').write_text('')
            Path(t, 'blank.todo.psv').write_text('\n \n')
            Path(t, 'blank.plan.psv').write_text('\n')
            self.assertEqual(self.queues(t), 'tasks')

    def test_no_queues(self):
        with TemporaryDirectory() as t:
            self.assertEqual(self.queues(t), '')

    def test_plan_only_queue_listed(self):
        with TemporaryDirectory() as t:
            Path(t, 'later.plan.psv').write_text('2024-02-11|c\n')
            Path(t, 'later.todo.psv').write_text('')
            self.assertEqual(self.queues(t), 'later')

    def test_deleted_todos_hide_queue(self):
        with TemporaryDirectory() as t:
            Path(t, 'tasks.todo.psv').write_text('a\n')
            Path(t, 'myqueue.todo.psv').write_text('x\ny\n')
            Path(t, 'myqueue.done.psv').write_text('2021-02-14|d\n')
            self.assertEqual(self.run_app(t, 'queues'), 'myqueue\ntasks')
            self.run_app(t, 'delete', '-q', 'myqueue', '--yes', '1-')
            self.assertEqual(self.run_app(t, 'queues'), 'tasks')

    def test_deleted_todos_with_plan_still_listed(self):
        with TemporaryDirectory() as t:
            Path(t, 'myqueue.todo.psv').write_text('x\n')
            Path(t, 'myqueue.plan.psv').write_text('2099-01-01|later\n')
            self.run_app(t, 'delete', '-q', 'myqueue', '--yes', '1-')
            self.assertEqual(Path(t, 'myqueue.todo.psv').read_text(), '')
            self.assertEqual(self.run_app(t, 'queues'), 'myqueue')

    def test_hidden_queue_kept_and_reactivated_by_add(self):
        with TemporaryDirectory() as t:
            done = '2021-02-14|d\n'
            Path(t, 'myqueue.todo.psv').write_text('x\n')
            Path(t, 'myqueue.done.psv').write_text(done)
            self.run_app(t, 'delete', '-q', 'myqueue', '--yes', '1-')
            self.assertEqual(self.run_app(t, 'queues'), '')
            self.assertEqual(sorted(p.name for p in Path(t).glob('*.psv')),
                             ['myqueue.done.psv', 'myqueue.todo.psv'])
            self.assertEqual(Path(t, 'myqueue.done.psv').read_text(), done)
            self.run_app(t, 'add', '-q', 'myqueue', 'y')
            self.assertEqual(self.run_app(t, 'queues'), 'myqueue')
            self.assertEqual(Path(t, 'myqueue.done.psv').read_text(), done)

    def test_hidden_queue_reactivated_by_save(self):
        with TemporaryDirectory() as t:
            Path(t, 'myqueue.done.psv').write_text('2021-02-14|d\n')
            self.assertEqual(self.queues(t), '')
            s = FileStorage(t)
            plan = s.get_collection('myqueue', 'plan')
            plan.append(Item.from_markup(
                'later', state='plan', plan_date='2099-01-01'))
            plan.changed = True
            s.save()
            self.assertEqual(self.queues(t), 'myqueue')
