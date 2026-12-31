from datetime import datetime
from functools import cached_property
from importlib import import_module
import json

from wizlib.command import WizCommand
from wizlib.inputs import Input

from busy.model.collection import Collection
from busy.error import BusyError
from busy.model.configured import ConfiguredQueue
from busy.storage.file_storage import QUEUE_NAME_RULE, is_valid_queue_name
from busy.util.selector import is_positional


class BusyCommand(WizCommand):
    """Base for all Busy commands."""


QUEUE_HELP = ("Name of the queue to work on: letters, digits and hyphens "
              "only (default: tasks)")

FILTER_HELP = ("Which items to act on: sequence numbers (3), ranges (2-5, "
               "3- for 3 to the end, - for the last item), tags (errands, "
               "daily+admin for both, ~done to exclude) or named filters "
               "(grep:text, id:A003KP, val:i456, planmin:/planmax:/"
               "donemin:/donemax: with a date). Each command has its own "
               "default selection")

STATE_HELP = ("Which collection of the queue to work on: todo (current "
              "items), plan (deferred to a date) or done (finished)")


class QueueCommand(BusyCommand):
    """Base for commands that work on the default collection of one queue"""

    queue_name: str = Input('tasks', name='queue', short='q',
                            help=QUEUE_HELP)
    filter: list[str] = Input(positional=True, help=FILTER_HELP)
    collection_state: str = 'todo'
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

    def prepare(self):
        """Check the queue, apply the default filter and stop the timer (in
        memory only; nothing is saved until execute()). On the CLI it may
        run again with new inputs, so it starts afresh."""
        super().prepare()
        for cached in ('queue', '_collection'):
            self.__dict__.pop(cached, None)
        if not self.queue_name:
            self.need('queue_name', 'invalid', 'A queue name is required')
            return
        if not is_valid_queue_name(self.queue_name):
            self.need('queue_name', 'invalid',
                      f"Invalid queue name '{self.queue_name}': " +
                      QUEUE_NAME_RULE)
            return
        try:
            self.queue.validate_is_active()
        except BusyError as error:
            self.need('queue_name', 'invalid', str(error))
            return
        if not self.provided('filter'):
            self.filter = self.default_filter
        if self.is_timed:
            self.stop_current_task_timer()

    @property
    def by_id_filter(self):
        """The selected items as id: filters, for selecting them again
        stably"""
        return [f"id:{i.id}" for i in self.selected_items if i.id]

    def check_position(self):
        """If the filter selects by position (sequence numbers, ranges or a
        default such as the top item), mark the selection as positional, so
        that a protocol request that needs more gets the incomplete error,
        with a message naming the items' IDs, instead of needs"""
        if is_positional(self.complete_filter):
            ids = self.by_id_filter
            if ids:
                message = 'Selected by position; resubmit with filter ' + \
                    json.dumps(ids)
            else:
                message = 'Selected by position; resubmit with stable ' + \
                    'references'
            self.by_position(message)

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
    collection_state: str = Input(
        'todo', name='state', short='s', choices=states,
        help=STATE_HELP + " (default: todo)")


class MultiCollectionCommand(CollectionCommand):
    """Base for commands that work on an optional user-specified collection. If
    no collection is specified, then numeric filters don't work and the command
    must be read-only."""

    states = ['done', 'todo', 'plan', 'multi']
    collection_state: str = Input(
        'todo', name='state', short='s', choices=states,
        help=STATE_HELP + "; multi combines all three, for reading only " +
        "(default: todo)")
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
