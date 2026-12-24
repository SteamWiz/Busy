from inspect import cleandoc

from wizlib.parser import WizHelpAction, WizParser

from busy import BusyApp
from busy.command import BusyCommand
from busy.test_case import BusyTestCase


def commands():
    """Every command class users can run"""
    return sorted(BusyCommand.family_members('name'), key=lambda c: c.name)


def own_actions(cls):
    """Arguments the class's add_args() adds, except --help"""
    parser = WizParser()
    cls.add_args(parser)
    return [a for a in parser._actions if not isinstance(a, WizHelpAction)]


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

    def test_every_argument_has_help(self):
        for cls in commands():
            for action in own_actions(cls):
                with self.subTest(command=cls.name, arg=action.dest):
                    self.assertTrue(
                        action.help and action.help.strip(),
                        f"{cls.__name__} argument {action.dest} has no help")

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

    def test_description_not_overwritten(self):
        parser = WizParser(description='Already set')
        BusyCommand.family_member('name', 'simple').add_args(parser)
        self.assertEqual(parser.description, 'Already set')
