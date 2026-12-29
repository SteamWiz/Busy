# Handy test case helpers, in the main library for plugin developers

from contextlib import contextmanager
from datetime import date, datetime
from unittest.mock import Mock, patch

from wizlib.outcome import Failed
from wizlib.test_case import WizLibTestCase

from busy.error import BusyError


class BusyTestCase(WizLibTestCase):

    @staticmethod
    def mock_storage(o, p, d=None):
        def gc(q, s='todo'):
            if s == 'todo':
                return o
            elif s == 'plan':
                return p
            elif s == 'done':
                return d
        s = Mock()
        s.get_collection.side_effect = gc
        return s

    @staticmethod
    def patchtime(*t):
        return patch('busy.util.date_util.now',
                     lambda: datetime(*t))

    @staticmethod
    def patchday(*d):
        return patch('busy.util.date_util.today',
                     lambda: date(*d))

    @contextmanager
    def assertFails(self, error=BusyError):
        """Assert that a command run through the app (parse_run(), run() or
        perform()) raises error. WizLib reports it as Failed, with the
        original exception as its cause, which the context's exception is
        set to."""
        with self.assertRaises(Failed) as context:
            yield context
        cause = context.exception.__cause__
        self.assertIsInstance(cause, error)
        context.exception = cause
