# The command line on WizLib 5: the --queue option, interactive commands,
# and no default command

from argparse import ArgumentError
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from busy import BusyApp
from busy.test_case import BusyTestCase


class TestCLI(BusyTestCase):

    def setUp(self):
        super().setUp()
        self.temp = TemporaryDirectory()
        self.dir = Path(self.temp.name)
        self.config = self.dir / 'busy.yml'
        self.config.write_text(
            f"busy:\n  storage:\n    directory: {self.dir}\n")

    def tearDown(self):
        self.temp.cleanup()
        super().tearDown()

    def app(self):
        return BusyApp(config=str(self.config))

    def start(self, *args):
        """Run busy as from the shell; return the exit status, stdout and
        stderr"""
        with self.patchout() as out, self.patcherr() as err:
            try:
                BusyApp.start('--config', str(self.config), *args)
                status = 0
            except SystemExit as exit:
                status = exit.code
        return status, out.getvalue(), err.getvalue()

    # --queue/-q takes exactly one value

    def test_queue_option(self):
        for option, item in (('-q', 'Milk'), ('--queue', 'Eggs')):
            with self.subTest(option=option):
                status, out, err = self.start('add', option, 'shopping',
                                              item)
                self.assertEqual(status, 0)
        status, out, err = self.start('view', '-q', 'shopping')
        self.assertEqual(out, 'Milk\nEggs')
        self.assertFalse((self.dir / 'tasks.todo.psv').exists())

    def test_queue_option_with_filter(self):
        self.start('add', '-q', 'shopping', 'Milk')
        self.start('add', '-q', 'shopping', 'Eggs')
        status, out, err = self.start('view', '-q', 'shopping', '2')
        self.assertEqual(out, 'Eggs')

    def test_bare_queue_option_is_a_usage_error(self):
        for args in (('add', 'Milk', '-q'), ('view', '-q'),
                     ('done', '--queue'), ('simple', '-q', '--state', 'todo')):
            with self.subTest(args=args):
                status, out, err = self.start(*args)
                self.assertEqual(status, 2)
                self.assertIn('expected one argument', err)
                self.assertNotIn('Traceback', err)
                with self.assertRaises(ArgumentError):
                    self.app().parse_run(*args)
        self.assertEqual(sorted(p.name for p in self.dir.iterdir()),
                         ['busy.yml'])

    def test_empty_queue_name_is_invalid(self):
        status, out, err = self.start('view', '-q', '')
        self.assertEqual(status, 2)
        self.assertIn('invalid queue: A queue name is required', err)

    def test_queue_name_must_match_pattern(self):
        for name in ('../escaped', 'a b.c', 'a/b'):
            with self.subTest(name=name):
                status, out, err = self.start('add', '-q', name, 'x')
                self.assertEqual(status, 2)
                self.assertIn(f"invalid queue: Invalid queue name '{name}': "
                              "letters, digits and hyphens only", err)
        self.assertEqual(sorted(p.name for p in self.dir.iterdir()),
                         ['busy.yml'])
        self.assertFalse((self.dir.parent / 'escaped.todo.psv').exists())

    # Interactive commands work on the CLI

    def test_edit_on_cli(self):
        self.start('add', 'a')
        with patch('busy.util.edit.edit_text', lambda s, i: 'b\n'):
            status, out, err = self.start('edit')
        self.assertEqual(status, 0)
        status, out, err = self.start('simple')
        self.assertEqual(out, 'b')

    def test_manage_on_cli(self):
        self.start('add', 'a')
        self.start('add', 'b')
        with patch('busy.util.edit.edit_text', lambda s, i: 'c\nd\n'):
            status, out, err = self.start('manage')
        self.assertEqual(status, 0)
        status, out, err = self.start('view')
        self.assertEqual(out, 'c\nd')

    def test_print_on_cli(self):
        self.start('add', 'a #x')
        with patch('busy.command.print_command.Checklist') as checklist:
            status, out, err = self.start('print')
        self.assertEqual(status, 0)
        checklist.return_value.generate.assert_called_once_with(
            'Tasks (Todo)', ['a'])

    # No default command: plain `busy` serves the app protocol, and run()
    # without a command doesn't fall back to `busy simple`

    def test_no_default_command(self):
        self.start('add', 'a')
        app = self.app()
        with self.patchout() as out, self.patcherr() as err:
            status = app.parse_run()
        self.assertEqual(status, 2)
        self.assertEqual(out.getvalue(), '')
        self.assertIn('a command is required', err.getvalue())

    def test_simple(self):
        self.start('add', 'a #x')
        status, out, err = self.start('simple')
        self.assertEqual(out, 'a #x')

    # Confirmation on the CLI

    def test_done_without_terminal_needs_confirmation(self):
        self.start('add', 'a')
        status, out, err = self.start('done')
        self.assertEqual(status, 2)
        self.assertIn('confirm: Done 1 item?', err)
        status, out, err = self.start('simple')
        self.assertEqual(out, 'a')

    def test_done_yes(self):
        self.start('add', 'a')
        self.start('add', 'b')
        status, out, err = self.start('done', '--yes')
        self.assertEqual(status, 0)
        self.assertIn('b', err)
        status, out, err = self.start('simple')
        self.assertEqual(out, 'b')

    def test_done_cancelled_at_terminal(self):
        self.start('add', 'a')
        with self.patch_terminal(), self.patch_ttyin('n'):
            status, out, err = self.start('done')
        self.assertEqual(status, 0)
        self.assertIn('Cancelled', err)
        status, out, err = self.start('simple')
        self.assertEqual(out, 'a')
