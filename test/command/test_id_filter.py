from unittest.mock import Mock

from busy.command.drop_and_pop_command import DropCommand
from busy.command.drop_and_pop_command import PopCommand
from busy.command.view_command import ViewCommand
from busy.model.collection.todo_collection import TodoCollection
from busy.model.item import Item
from busy.test_case import BusyTestCase
from busy.util.selector import IdCriterium
from busy.util.selector import Selector


class TestIdFilter(BusyTestCase):

    def collection(self):
        return TodoCollection([
            Item.from_markup('a #x ?A003KA'),
            Item.from_markup('b #y %v1 ?A003KB'),
            Item.from_markup('c #x %v1 ?A003KC'),
            Item.from_markup('d'),
        ])

    def view(self, *filter):
        app = Mock()
        app.storage.get_collection.return_value = self.collection()
        return ViewCommand(app, filter=list(filter)).execute()

    def test_view_single_id(self):
        self.assertEqual(self.view('id:A003KB'), 'b')

    def test_id_criterium_type(self):
        s = Selector(['id:A003KB'])
        self.assertIsInstance(s.filter_groups[3][0], IdCriterium)

    def test_view_case_insensitive(self):
        self.assertEqual(self.view('id:a003kb'), 'b')

    def test_view_leading_question_mark(self):
        self.assertEqual(self.view('id:?A003KB'), 'b')

    def test_no_partial_match(self):
        self.assertIsNone(self.view('id:A003K'))

    def test_pop_by_id(self):
        o = self.collection()
        app = Mock()
        app.storage.get_collection.return_value = o
        PopCommand(app, filter=['id:A003KC']).execute()
        self.assertEqual([i.base for i in o], ['c', 'a', 'b', 'd'])

    def test_drop_by_id(self):
        o = self.collection()
        app = Mock()
        app.storage.get_collection.return_value = o
        DropCommand(app, filter=['id:A003KA']).execute()
        self.assertEqual([i.base for i in o], ['b', 'c', 'd', 'a'])

    def test_multiple_ids_in_queue_order(self):
        self.assertEqual(self.view('id:A003KC', 'id:A003KA'), 'a\nc')

    def test_multiple_ids_one_unmatched(self):
        self.assertEqual(self.view('id:NOPE00', 'id:A003KB'), 'b')

    def test_id_and_tag(self):
        self.assertEqual(self.view('id:A003KA', 'id:A003KB', 'x'), 'a')

    def test_id_and_number(self):
        self.assertEqual(self.view('id:A003KA', 'id:A003KC', '2-'), 'c')

    def test_id_and_val(self):
        self.assertEqual(self.view('id:A003KA', 'id:A003KB', 'val:v1'), 'b')

    def test_id_and_grep(self):
        self.assertEqual(self.view('id:A003KA', 'grep:b'), None)
        self.assertEqual(self.view('id:A003KB', 'grep:b'), 'b')

    def test_id_and_exclusion(self):
        self.assertEqual(self.view('id:A003KA', 'id:A003KB', '~x'), 'b')

    def test_unknown_id_selects_nothing(self):
        self.assertIsNone(self.view('id:ZZZZZZ'))

    def test_item_without_id_never_matches(self):
        self.assertFalse(Item.from_markup('d').filter_id(''))
        self.assertFalse(Item.from_markup('d').filter_id('?'))
