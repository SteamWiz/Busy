from wizlib.parser import WizParser

from busy.command import QueueCommand
from busy.util import date_util


def is_today_or_earlier(plan):
    return plan.plan_date <= date_util.today()


class ActivateCommand(QueueCommand):
    """Move planned items back onto the todo list, by default everything
    planned for today or earlier."""

    timing: str = ""
    yes: bool = None
    collection_state: str = 'plan'
    name = 'activate'
    default_filter = [is_today_or_earlier]
    is_writer = True

    @classmethod
    def add_args(cls, parser: WizParser):
        super().add_args(parser)
        # parser.add_argument('--timing', '-t', default='today')
        cls.add_yes_arg(parser)

    def handle_vals(self):
        super().handle_vals()
        if self.selection:
            if not self.provided('yes'):
                self.app.ui.send(self.selected_items_list)
                intro = f"Activate {self.summarize()}"
                self.confirm(intro)

    # Activated items are appended to the end of the todo list, so the top
    # item usually doesn't change. Only touch the timer when it does, so the
    # unchanged top item's timing data is left alone.

    def stop_current_task_timer(self):
        """Remember the current top task instead of stopping its timer"""
        todos = self.app.storage.get_collection('tasks', 'todo')
        self._previous_top = todos[0] if len(todos) > 0 else None

    def start_current_task_timer(self):
        """If the top task changed, stop the old one's timer and start the
        new one's; otherwise leave the timing data untouched"""
        todos = self.app.storage.get_collection('tasks', 'todo')
        previous = getattr(self, '_previous_top', None)
        current = todos[0] if len(todos) > 0 else None
        if current is previous:
            return
        if previous is not None:
            previous.stop_timer()
            todos.changed = True
        super().start_current_task_timer()

    @QueueCommand.wrap
    def execute(self):
        self.validate_selection()
        # self.validate_tag_interdependencies(self.selected_items)
        todos = self.app.storage.get_collection(self.queue_name)
        activated = self.collection.delete(self.selected_indices)
        for item in activated:
            item.state = 'todo'
        todos.extend(activated)
        self.set_next_item_status()
