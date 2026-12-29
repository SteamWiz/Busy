from busy.command import QueueCommand
from busy.util import date_util


def is_today_or_earlier(plan):
    return plan.plan_date <= date_util.today()


class ActivateCommand(QueueCommand):
    """Move planned items back onto the todo list, by default everything
    planned for today or earlier."""

    collection_state: str = 'plan'
    name = 'activate'
    default_filter = [is_today_or_earlier]
    is_writer = True
    confirms = True

    def prepare(self):
        super().prepare()
        if self.issues:
            return
        if self.selection:
            self.check_position()
            self.confirm(f"Activate {self.summarize()}?",
                         preview=self.selected_items_list)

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
