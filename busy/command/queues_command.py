from busy.command import BusyCommand


class QueuesCommand(BusyCommand):
    """List the names of the active queues: those with at least one todo or
    plan item."""

    name = 'queues'

    @BusyCommand.wrap
    def execute(self):
        """Get the names of the active queues. Cache nothing."""
        names = sorted(self.app.storage.active_queue_names)
        return '\n'.join(names)
