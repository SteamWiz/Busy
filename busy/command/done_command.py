from wizlib.inputs import Input

from busy.command import QueueCommand
from busy.command.defer_command import Deferable
from busy.util import date_util


class DoneCommand(Deferable):
    """Mark items as done, by default the top one, and optionally plan the
    next occurrence for a later date."""

    name = 'done'

    when: str = Input(
        name='defer', short='d',
        help='Also plan a new copy of each item for this date, e.g. '
        'tomorrow, 4d or 2026-10-28; defaults to the items\' repeat '
        'value')
    is_writer = True
    confirms = True

    def prepare(self):
        super().prepare()
        if self.issues:
            return
        if self.selected_indices:
            self.check_position()
            if self.check_when():
                intro = f"Done {self.summarize()}"
                if self.plan_date:
                    intro += f" and defer to {self.plan_date}"
                self.confirm(f"{intro}?", preview=self.selected_items_list)

    @QueueCommand.wrap
    def execute(self):
        self.validate_selection()
        # self.validate_tag_interdependencies(self.selected_items)
        dones = self.app.storage.get_collection(self.queue_name, 'done')
        plans = self.app.storage.get_collection(self.queue_name, 'plan')
        # Before the items leave the collection, which changes the selection
        plan_date = self.plan_date
        items = self.collection.delete(self.selected_indices)
        nexts = [i.done(done_date=date_util.today(), plan_date=plan_date)
                 for i in items]
        nexts = [n for n in nexts if n]
        dones += items
        plans += nexts
        self.set_next_item_status()
