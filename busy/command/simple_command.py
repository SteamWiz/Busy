from busy.command import CollectionCommand

# Like base but with the tags


class SimpleCommand(CollectionCommand):
    """Show items as plain text with their tags, by default just the top
    one."""

    name = "simple"

    @CollectionCommand.wrap
    def execute(self):
        # # Check for tag interdependency warnings
        # self.check_and_set_validation_warnings()

        return self.output_items(lambda i: i.simple)
