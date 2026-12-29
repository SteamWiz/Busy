from busy.command import CollectionCommand
from busy.util.edit import edit_items


class EditorCommandBase(CollectionCommand):
    """Base for commands that open items in a text editor."""

    is_writer = True

    # Opens an editor, so it needs a person at a terminal
    interactive = True

    @CollectionCommand.wrap
    def execute(self):
        command = self.app.config.get('editor') or 'emacs'
        edit_items(self.collection,
                   self.selected_indices, command)
        self.validate_selection()

        # Check for tag interdependency warnings after editing
        # self.check_and_set_validation_warnings(self.set_next_item_status)
        self.set_next_item_status()


class EditOneItemCommand(EditorCommandBase):
    """Edit items in a text editor, by default just the top one."""

    name = "edit"


class EditManyCommand(EditorCommandBase):
    """Edit items in a text editor, by default the whole list."""

    name = 'manage'
    default_filter = ["1-"]
