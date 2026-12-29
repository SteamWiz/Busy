import re

from jinja2.sandbox import SandboxedEnvironment

from busy.command import CollectionCommand, MultiCollectionCommand
from busy.error import BusyError
from busy.model.item import Item

from wizlib.inputs import Input


class ReportCommand(MultiCollectionCommand):
    """Output each item formatted with a Jinja2 template."""

    name = 'report'
    line: str = Input(
        short='l',
        help='Jinja2 template applied to each item, e.g. '
        '"{{ base }} ({{ tags }})"')

    @CollectionCommand.wrap
    def execute(self):
        items = self.selection
        result = [self.formatted(x, m) for x, m in items]
        return '\n'.join(result)

    def formatted(self, index, item):
        # return self.line.format(**vars(item))
        template = SandboxedEnvironment().from_string(self.line)
        return template.render(item.formattable)
