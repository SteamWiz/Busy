from random import choice

from busy.command import QueueCommand


class DropCommand(QueueCommand):
    """Move items to the bottom of the list, by default the top one."""

    name = 'drop'
    default_filter = [1]
    is_writer = True

    @QueueCommand.wrap
    def execute(self):
        if self.selected_indices:
            lolist, hilist = self.collection.split(self.selected_indices)
            self.collection.data = hilist + lolist
        self.set_next_item_status()


class PopCommand(QueueCommand):
    """Move items to the top of the list, by default the last one."""

    name = 'pop'
    default_filter = ['-']
    is_writer = True

    @QueueCommand.wrap
    def execute(self):
        if self.selected_indices:
            hilist, lolist = self.collection.split(self.selected_indices)
            self.collection.data = hilist + lolist
        self.set_next_item_status()


class PickCommand(QueueCommand):
    """Move one randomly chosen item from the selection to the top of the
    list."""

    name = 'pick'
    default_filter = ['1-']
    is_writer = True

    @QueueCommand.wrap
    def execute(self):
        if self.selected_indices:
            index = choice(self.selected_indices)
            item = self.collection[index]
            hilist, lolist = self.collection.split([index])
            self.collection.data = hilist + lolist
        self.set_next_item_status()


class Pop1Command(QueueCommand):
    """Move the first item in the selection to the top of the list."""

    name = 'pop1'
    default_filter = ['1-']
    is_writer = True

    @QueueCommand.wrap
    def execute(self):
        if self.selected_indices:
            index = self.selected_indices[0]
            hilist, lolist = self.collection.split([index])
            self.collection.data = hilist + lolist
        self.set_next_item_status()
