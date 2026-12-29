from wizlib.inputs import Input

from busy.command import CollectionCommand


class UpdateCommand(CollectionCommand):
    """Change items in place: add tags, remove tags or set data values."""

    name = 'update'
    is_writer = True
    add_tags: list[str] = Input(
        name='add-tag',
        help='Add a tag to the selected items; may be repeated')
    remove_tags: list[str] = Input(
        name='remove-tag',
        help='Remove a tag from the selected items; may be repeated')
    set_vals: list[str] = Input(
        name='set-val',
        help='Set a data value on the selected items, written as its '
        'one-letter key followed by the value, e.g. i456; may be repeated')

    @CollectionCommand.wrap
    def execute(self):
        for item in self.selected_items:
            for tag in (self.add_tags or []):
                item.tags.add(tag.lower())
            for tag in (self.remove_tags or []):
                item.tags.discard(tag.lower())
            for val in (self.set_vals or []):
                item.vals[val[0]] = val[1:]
        self.collection.changed = True
