from inspect import cleandoc

from wizlib.inputs import inputs

from busy import BusyApp
from busy.command import BusyCommand
from busy.test_case import BusyTestCase


def commands():
    """Every command class users can run"""
    return sorted(BusyCommand.family_members('name'), key=lambda c: c.name)


class TestHelp(BusyTestCase):

    def test_found_commands(self):
        names = {c.name for c in commands()}
        self.assertTrue({'simple', 'add', 'done', 'view', 'queues'} <= names)

    def test_every_command_has_docstring(self):
        for cls in commands():
            with self.subTest(command=cls.name):
                doc = cls.__dict__.get('__doc__')
                self.assertTrue(doc and doc.strip(),
                                f"{cls.__name__} has no docstring")

    def test_every_input_has_help(self):
        for cls in commands():
            for input in inputs(cls).values():
                with self.subTest(command=cls.name, input=input.name):
                    self.assertTrue(
                        input.help and input.help.strip(),
                        f"{cls.__name__} input {input.name} has no help")

    def test_help_shows_docstring(self):
        app = BusyApp()
        for cls in commands():
            with self.subTest(command=cls.name):
                with self.patchout() as out, self.patcherr():
                    app.parse_run(cls.name, '--help')
                text = ' '.join(out.getvalue().split())
                doc = ' '.join(cleandoc(cls.__doc__).split())
                self.assertIn(doc, text)

    def test_help_shows_argument_help(self):
        app = BusyApp()
        with self.patchout() as out, self.patcherr():
            app.parse_run('add', '--help')
        self.assertIn('--when', out.getvalue())
        self.assertIn('Plan the new item', out.getvalue())

    def test_confirming_command_help_shows_yes(self):
        app = BusyApp()
        with self.patchout() as out, self.patcherr():
            app.parse_run('done', '--help')
        self.assertIn('--yes', out.getvalue())

    def test_queue_help_states_name_rule(self):
        app = BusyApp()
        with self.patchout() as out, self.patcherr():
            app.parse_run('add', '--help')
        text = ' '.join(out.getvalue().split())
        self.assertIn('--queue', text)
        self.assertIn('letters, digits and hyphens', text)
