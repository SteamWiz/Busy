from wizlib.inputs import Input

from busy.command import CollectionCommand
from busy.util.checklist import Checklist


class PrintCommand(CollectionCommand):
    """Make a printable PDF checklist of items, by default all of them."""

    long: bool = Input(
        short='l',
        help='Print the full BusyML markup of each item instead of just its '
        'text')
    default_filter = ["1-"]
    name = "print"

    # Opens the PDF in a viewer, so it needs a person at a terminal
    interactive = True

    @CollectionCommand.wrap
    def execute(self):  # pragma: nocover
        if self.long:
            tasks = [i.markup for i in self.selected_items]
        else:
            tasks = [i.base for i in self.selected_items]
        queue = self.queue_name.capitalize()
        state = self.collection_state.capitalize()
        filter = (": "+",".join(self.filter)) \
            if (self.filter != self.default_filter) else ""
        title = f"{queue} ({state}{filter})"
        checklist = Checklist()
        checklist.generate(title, tasks)
