from wizlib.inputs import Input

from busy.command import QueueCommand
from busy.error import BusyError
from busy.util import date_util


class Deferable(QueueCommand):
    """Base for commands that can move items onto the plan for a later
    date."""

    is_writer = True
    when: str = None

    @property
    def repeat_when(self):
        """The repeat value shared by the selected items, or None. Raise
        BusyError if they have different repeat values."""
        repeats = set(i.repeat for i in self.selected_items if i.repeat)
        if len(repeats) > 1:
            raise BusyError('Items have different repeat values')
        return next(iter(repeats), None)

    @property
    def effective_when(self):
        """The date to plan for, as given, or else the items' repeat
        value"""
        return self.when or self.repeat_when

    @property
    def plan_date(self):
        when = self.effective_when
        return date_util.relative_date(when) if when else None

    def check_when(self):
        """Record an issue if there's a date to plan for but it isn't valid.
        Return whether the date (if any) is valid."""
        when = self.effective_when
        if when and not self.plan_date:
            self.need('when', 'invalid', f"Invalid time '{when}'",
                      default='tomorrow')
            return False
        return True


class DeferCommand(Deferable):
    """Move items from the todo list onto the plan for a later date."""

    when: str = Input(
        short='w',
        help='Date to defer to, e.g. tomorrow, 4d, 12, 7-4 or 2026-10-28; '
        'defaults to the items\' repeat value, or asked for')
    name = 'defer'
    confirms = True

    def prepare(self):
        super().prepare()
        if self.issues:
            return
        if self.selected_indices:
            self.check_position()
            if not self.effective_when:
                self.need('when', 'missing', 'When', default='tomorrow')
            elif self.check_when():
                self.confirm(
                    f"Defer {self.summarize()} to {self.plan_date}?",
                    preview=self.selected_items_list)

    @QueueCommand.wrap
    def execute(self):
        # self.validate_tag_interdependencies(self.selected_items)
        if self.selected_indices:
            # Before the items leave the collection, which changes the
            # selection
            plan_date = self.plan_date
            if not plan_date:
                raise BusyError('Invalid date')
            plans = self.app.storage.get_collection(self.queue_name, 'plan')
            items = self.collection.delete(self.selected_indices)
            for item in items:
                item.plan(plan_date)
            plans += items
            self.set_next_item_status()
