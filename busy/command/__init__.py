from datetime import datetime
from functools import cached_property
from importlib import import_module
from inspect import cleandoc

from wizlib.command import WizCommand
from wizlib.parser import WizParser
from wizlib.ui import Choice, Chooser
from wizlib.command import CommandCancellation

from busy.model.collection import Collection
from busy.error import BusyError
from busy.model.configured import ConfiguredQueue


class BusyCommand(WizCommand):
    """Base for all Busy commands."""

    default = 'simple'

    @classmethod
    def add_args(cls, parser: WizParser):
        super().add_args(parser)
        cls.add_description(parser)

    @classmethod
    def add_description(cls, parser: WizParser):
        """Show the command's own docstring at the top of its --help"""
        doc = cls.__dict__.get('__doc__')
        if doc and not parser.description:
            parser.description = cleandoc(doc)

    # TODO: Move to wizlib
    @staticmethod
    def add_yes_arg(parser: WizParser):
        parser.add_argument('--yes', '-y', action='store_true', default=None,
                            help='Skip the confirmation prompt and go ahead')

    # TODO: Move to wizlib
    def confirm(self, verb, *other_actions):
        """Ensure that a command is confirmed by the user"""
        if self.provided('yes'):
            return self.yes
        else:
            def cancel():
                raise CommandCancellation('Cancelled')
            chooser = Chooser(f"{verb}?", 'OK', [
                Choice('OK', '\n', True),
                Choice('cancel', 'c', cancel)
            ])
            for action in other_actions:
                name = action.name if hasattr(action, 'name') else 'other'
                key = action.key if hasattr(action, 'key') else 'o'
                chooser.add_choice(name, key, action)
            choice = self.app.ui.get_option(chooser)
            if type(choice) is bool:
                self.yes = choice
            return choice


QUEUE_HELP = "Name of the queue to work on (default: tasks)"

FILTER_HELP = ("Which items to act on: sequence numbers (3), ranges (2-5, "
               "3- for 3 to the end, - for the last item), tags (errands, "
               "daily+admin for both, ~done to exclude) or named filters "
               "(grep:text, id:A003KP, val:i456, planmin:/planmax:/"
               "donemin:/donemax: with a date). Each command has its own "
               "default selection")


class QueueCommand(BusyCommand):
    """Base for commands that work on the default collection of one queue"""

    queue_name: str = 'tasks'
    collection_state: str = 'todo'
    filter: list = None
    default_filter = [1]
    named_filters: list = []
    is_writer = False

    @property
    def collection(self):
        """Return the collection object being queried, usually todo"""
        if not hasattr(self, '_collection'):
            self._collection = self.app.storage.get_collection(
                self.queue_name, self.collection_state)
        return self._collection

    @property
    def complete_filter(self):
        """Simple filters plus named filters"""
        return self.filter + self.named_filters

    @property
    def selection(self):
        """Pairs (index, item) selected by filter"""
        return self.collection.selection(
            *self.complete_filter)

    @property
    def selected_indices(self):
        """Indices selected by filter"""
        return [i for i, t in self.selection]

    @property
    def selected_items(self):
        """Items in the selection"""
        return [t for i, t in self.selection]

    @property
    def selected_items_list(self):
        """Simple text list of selected items"""
        return '\n'.join([i.listable for i in self.selected_items])

    def time_value(self, minutes):
        """Estimated value of effort, usable for billable hours, rounded to one
        decimal place"""
        if not hasattr(self, '_multiplier'):
            self._multiplier = self.app.config.get('busy-multiplier') or 1.0
        adjusted_minutes = int(self._multiplier * minutes)
        return f"{adjusted_minutes//60}h{adjusted_minutes % 60}m"

    def summarize(self, items: list = None):
        if items is None:
            items = self.selected_items
        if len(items) == 1:
            result = "1 item"
        elif len(items) > 1:
            result = str(len(items)) + " items"
        else:
            return "nothing"
        elapsed = sum(i.elapsed_minutes for i in items)
        if elapsed:
            result += f" ({self.time_value(elapsed)})"
        return result

    @classmethod
    def add_args(cls, parser: WizParser):
        super().add_args(parser)
        parser.add_argument('--queue', '-q', default='tasks', nargs='?',
                            dest='queue_name', help=QUEUE_HELP)
        parser.add_argument('filter', nargs="*", help=FILTER_HELP)

    @cached_property
    def queue(self):
        """The object holding the Queue configuration including tag
        configuration"""
        return self.app.get_queue(self.queue_name)

    def validate_selection(self):
        for item in self.selected_items:
            self.queue.validate_tags(item.tags)

    @property
    def is_timed(self):
        """Test if this operation requires timing"""
        return self.queue_name == 'tasks' and \
            self.is_writer

    def handle_vals(self):
        """Apply default filter and stop the timer"""
        super().handle_vals()
        self.queue.validate_is_active()
        # self.validate_queue_active()
        if not self.provided('filter'):
            self.filter = self.default_filter
        if self.is_timed:
            self.stop_current_task_timer()

    # We use a crude system for measuring elapsed time, which involves setting
    # the start_time and elapased_minutes values on the first item in the tasks
    # queue

    def stop_current_task_timer(self):
        """Stop the timer on the current top task before performing an
        operation, if we're working with the tasks queue"""
        todos = self.app.storage.get_collection('tasks', 'todo')
        if len(todos) > 0:
            todos[0].stop_timer()
            todos.changed = True

    def start_current_task_timer(self):
        """Start the timer on the current top task after performing an
        operation, if we're working with the tasks queue"""
        todos = self.app.storage.get_collection('tasks', 'todo')
        if len(todos) > 0:
            todos[0].start_timer()
            todos.changed = True

    @BusyCommand.wrap
    def execute(self, method, *args, **kwargs):
        """Handle timing and save operation"""
        result = method(self, *args, **kwargs)
        if self.is_timed:
            self.start_current_task_timer()
        self.app.storage.save()
        return (result if result else None)

    def set_next_item_status(self):
        """Sets the status to the top item in the todo collection of this
        command's queue for convenient output"""
        todos = self.app.storage.get_collection(self.queue_name, 'todo')
        self.status = todos[0].simple if len(todos) else None

    def output_items(self, func, with_index=False):
        """Return some attribute of all the items in the collection"""
        if with_index:
            return '\n'.join(func(self.collection[i], i)
                             for i in self.selected_indices)
        else:
            return '\n'.join(func(i) for i in self.selected_items)


class CollectionCommand(QueueCommand):
    """Base for commands that work on a user-specified collection"""

    states = ['done', 'todo', 'plan']

    @classmethod
    def add_args(cls, parser: WizParser):
        super().add_args(parser)
        help = "Which collection of the queue to work on: todo (current " \
            "items), plan (deferred to a date) or done (finished)"
        if 'multi' in cls.states:
            help += "; multi combines all three, for reading only"
        help += " (default: todo)"
        parser.add_argument(
            '--state', '-s', action='store', default='todo',
            dest='collection_state', choices=cls.states, help=help)


class MultiCollectionCommand(CollectionCommand):
    """Base for commands that work on an optional user-specified collection. If
    no collection is specified, then numeric filters don't work and the command
    must be read-only."""

    states = ['done', 'todo', 'plan', 'multi']
    default_filter = []

    @property
    def collection(self):
        """Return the collection object being queried, which could include
        multiple states"""
        if self.collection_state == 'multi':
            if not hasattr(self, '_collection'):
                self._collection = Collection()
                for state in self.states[:-1]:
                    collection = self.app.storage.get_collection(
                        self.queue_name, state)
                    if collection:
                        self._collection += [i for i in collection]
            return self._collection
        else:
            return super().collection


class NullCommand(QueueCommand):
    """Do nothing except load and save a queue, which is useful for testing
    Busy itself."""

    name = 'null'

    @QueueCommand.wrap
    def execute(self):
        pass


class IntegrationCommand:
    """Mixin for commands that hand their work to a busy_* integration
    package."""

    def execute_integration(self):
        module = import_module('busy_' + self.integration)
        integration = module.Main()
        func = getattr(integration, self.name)
        result = func(self)
        return result
