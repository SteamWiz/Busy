from busy.command import CollectionCommand


class DeleteCommand(CollectionCommand):
    """Permanently remove items from a queue, by default the top one."""

    name = 'delete'
    key = 'd'
    default_filter = [1]
    is_writer = True
    confirms = True

    def prepare(self):
        super().prepare()
        if self.issues:
            return
        if self.selected_indices:
            self.check_position()
            self.confirm(f"Delete {self.summarize()}?",
                         preview=[str(i) for i in self.selected_items])

    # The indices were selected in prepare(), before confirmation.

    @CollectionCommand.wrap
    def execute(self):
        deleted = self.collection.delete(self.selected_indices)
        self.set_next_item_status()
