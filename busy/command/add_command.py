from wizlib.parser import WizParser

from busy.command import QUEUE_HELP, QueueCommand
from busy.error import BusyError
from busy.model.item import Item
from busy.util import date_util


class AddCommand(QueueCommand):
    """Add a new item to the bottom of a queue's todo list, or to its plan
    for a later date."""

    name = 'add'
    is_writer = True
    pop: bool = False
    when: str = ""

    @classmethod
    def add_args(cls, parser: WizParser):
        # Special case, no filter argument, so QueueCommand.add_args isn't
        # called
        cls.add_description(parser)
        parser.add_argument('--queue', '-q', default='tasks', nargs='?',
                            dest='queue_name', help=QUEUE_HELP)
        parser.add_argument(
            '--pop', '-p', action='store_true', default=None,
            help='Put the new item at the top of the todo list instead of '
            'the bottom')
        parser.add_argument(
            '--when', '-w',
            help='Plan the new item for a later date instead of adding it to '
            'the todo list, e.g. tomorrow, 4d, 7-4 or 2026-10-28')
        parser.add_argument(
            'markup', default="", nargs='?',
            help='The new item in BusyML, e.g. "Call the dentist #health"; '
            'asked for if omitted')

    @property
    def is_timed(self):
        """Adding a planned item (--when) leaves the top todo item alone, so
        don't stop and restart its timer"""
        return super().is_timed and not self.when

    def handle_vals(self):
        super().handle_vals()
        if not self.provided('markup'):
            self.markup = self.app.ui.get_text('Item: ')

    def check_when(self):
        """Return the plan date for --when, or None if --when wasn't given.
        Raise BusyError if --when was given but can't be parsed."""
        if not self.when:
            return None
        plan_date = date_util.relative_date(self.when)
        if not plan_date:
            raise BusyError(f"Invalid time '{self.when}'")
        return plan_date

    @QueueCommand.wrap
    def execute(self):
        if self.markup:
            plan_date = self.check_when() if self.provided('when') else None
            item = Item.from_markup(self.markup)
            self.queue.validate_tags(item.tags)
            # self.queue.validate_tags_active(item.tags)
            # self.validate_tags_active(item)
            # self.validate_tag_interdependencies([item])
            if plan_date:
                plans = self.app.storage.get_collection(
                    self.queue_name, 'plan')
                item.plan(plan_date)
                plans.append(item)
                self.set_next_item_status()
                return
            if self.pop:
                self.collection.insert(0, item)
            else:
                self.collection.append(item)
        self.set_next_item_status()
