import os
import stat
from datetime import datetime
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from busy.error import BusyError
from busy.model.collection import Collection
from busy.model.item import Item
from busy.storage.file_storage import FileStorage


class TestFileStorage(TestCase):

    def test_dir_provided(self):
        with TemporaryDirectory() as t:
            s = FileStorage(t)
            self.assertIsInstance(s.directory, Path)
            self.assertEqual(str(s.directory), t)

    def test_read_collection(self):
        with TemporaryDirectory() as t:
            with open(Path(t) / 'tasks.todo.psv', 'w') as f:
                f.write('a\nb\n')
            s = FileStorage(t)
            c = s.get_collection('tasks')
            self.assertEqual(c[0].markup, 'a')

    def test_invalid_queue_name_refused(self):
        with TemporaryDirectory() as t:
            s = FileStorage(Path(t) / 'data')
            for name in ('../escaped', 'a b.c', '', None):
                with self.subTest(name=name):
                    with self.assertRaises(BusyError):
                        s.get_collection(name)
            self.assertEqual(list(Path(t).iterdir()), [Path(t) / 'data'])

    def test_write_collection(self):
        with TemporaryDirectory() as t:
            s = FileStorage(t)
            c = s.get_collection('tasks')
            c.append(Item.from_markup('b'))
            s.save()
            with open(Path(t) / 'tasks.todo.psv', 'r') as f:
                x = f.read()
            self.assertEqual(x.strip(), 'b')

    def test_exists(self):
        with TemporaryDirectory() as t:
            with open(Path(t) / 'tasks.todo.psv', 'w') as f:
                f.write('a\nb\n')
            s = FileStorage(t)
            self.assertTrue(s.queue_exists('tasks'))

    def test_exists_not(self):
        with TemporaryDirectory() as t:
            with open(Path(t) / 'foo.plan.psv', 'w') as f:
                f.write('')
            s = FileStorage(t)
            self.assertFalse(s.queue_exists('foo'))


ORIGINAL = 'a !e30 !s202601011200\nb !e5\n'


def _interrupting_write(self, fileish, *args, **kwargs):
    """Stand-in for Collection.write_items that dies part-way through"""
    fileish.write('partial')
    fileish.flush()
    raise RuntimeError('interrupted')


class TestFileStorageAtomicSave(TestCase):

    def test_interrupted_save_keeps_original(self):
        with TemporaryDirectory() as t:
            path = Path(t) / 'tasks.todo.psv'
            path.write_text(ORIGINAL)
            s = FileStorage(t)
            c = s.get_collection('tasks')
            c[0].elapsed_minutes = 99
            c.append(Item.from_markup('c'))
            with patch.object(Collection, 'write_items', _interrupting_write):
                with self.assertRaises(RuntimeError):
                    s.save()
            self.assertFalse(s.locked)
            self.assertEqual(path.read_text(), ORIGINAL)
            self.assertEqual(sorted(os.listdir(t)),
                             ['.lock', 'tasks.todo.psv'])
            self.assertEqual(s.queue_names, {'tasks'})
            c = FileStorage(t).get_collection('tasks')
            self.assertEqual([i.base for i in c], ['a', 'b'])
            self.assertEqual(c[0].elapsed_minutes, 30)
            self.assertEqual(c[0].start_time, datetime(2026, 1, 1, 12, 0))
            self.assertEqual(c[1].elapsed_minutes, 5)

    def test_interrupted_replace_cleans_up(self):
        with TemporaryDirectory() as t:
            path = Path(t) / 'tasks.todo.psv'
            path.write_text(ORIGINAL)
            s = FileStorage(t)
            s.get_collection('tasks').append(Item.from_markup('c'))
            with patch('busy.storage.file_storage.os.replace',
                       side_effect=OSError('boom')):
                with self.assertRaises(OSError):
                    s.save()
            self.assertEqual(path.read_text(), ORIGINAL)
            self.assertEqual(sorted(os.listdir(t)),
                             ['.lock', 'tasks.todo.psv'])

    def test_save_format_unchanged(self):
        with TemporaryDirectory() as t:
            path = Path(t) / 'tasks.todo.psv'
            path.write_text(ORIGINAL)
            s = FileStorage(t)
            c = s.get_collection('tasks')
            c.append(Item.from_markup('c'))
            expected = StringIO()
            c.write_items(expected)
            s.save()
            # Same bytes as writing straight to the file (csv's \r\n kept)
            self.assertEqual(path.read_bytes(),
                             expected.getvalue().encode())
            self.assertEqual(path.read_text(), ORIGINAL + 'c\n')
            self.assertEqual(sorted(os.listdir(t)),
                             ['.lock', 'tasks.todo.psv'])

    def test_save_timing_round_trip(self):
        with TemporaryDirectory() as t:
            s = FileStorage(t)
            s.get_collection('tasks').append(
                Item.from_markup('a !e30 !s202601011200'))
            s.save()
            c = FileStorage(t).get_collection('tasks')
            self.assertEqual(c[0].elapsed_minutes, 30)
            self.assertEqual(c[0].start_time, datetime(2026, 1, 1, 12, 0))

    def test_new_file_mode_follows_umask(self):
        with TemporaryDirectory() as t:
            old = os.umask(0o027)
            try:
                s = FileStorage(t)
                s.get_collection('tasks').append(Item.from_markup('a'))
                s.save()
            finally:
                os.umask(old)
            mode = stat.S_IMODE((Path(t) / 'tasks.todo.psv').stat().st_mode)
            self.assertEqual(mode, 0o640)

    def test_existing_file_mode_kept(self):
        with TemporaryDirectory() as t:
            path = Path(t) / 'tasks.todo.psv'
            path.write_text(ORIGINAL)
            path.chmod(0o604)
            s = FileStorage(t)
            s.get_collection('tasks').append(Item.from_markup('c'))
            s.save()
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o604)

    def test_symlink_target_replaced(self):
        with TemporaryDirectory() as t, TemporaryDirectory() as real:
            real_path = Path(real) / 'tasks.todo.psv'
            real_path.write_text(ORIGINAL)
            link = Path(t) / 'tasks.todo.psv'
            link.symlink_to(real_path)
            s = FileStorage(t)
            s.get_collection('tasks').append(Item.from_markup('c'))
            s.save()
            self.assertTrue(link.is_symlink())
            self.assertEqual(real_path.read_text(), ORIGINAL + 'c\n')
            self.assertEqual(os.listdir(real), ['tasks.todo.psv'])
