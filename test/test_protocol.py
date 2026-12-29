# Protocol conformance: Busy served in protocol mode (an app started with no
# command reads JSON-RPC requests, one per line), run in-process with
# WizLibTestCase.protocol(). Each request gets a new app, as in a real
# session, so only what's saved to storage carries over.

from pathlib import Path
from tempfile import TemporaryDirectory

from busy import BusyApp
from busy.test_case import BusyTestCase

INCOMPLETE = -32001
INTERACTIVE = -32004


def run(id, command, inputs=None, confirm=None):
    params = {'command': command}
    if inputs is not None:
        params['inputs'] = inputs
    if confirm is not None:
        params['confirm'] = confirm
    return {'jsonrpc': '2.0', 'id': id, 'method': 'run', 'params': params}


class TestProtocol(BusyTestCase):

    def setUp(self):
        super().setUp()
        self.temp = TemporaryDirectory()
        self.dir = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()
        super().tearDown()

    def session(self, *requests, queues=None):
        """Run the requests in one protocol session and return the
        responses, keyed by id"""
        busy = {'storage': {'directory': str(self.dir)}}
        if queues is not None:
            busy['queues'] = queues
        responses = self.protocol(BusyApp, *requests,
                                  options={'config': {'busy': busy}})
        self.assertEqual(len(responses), len(requests))
        return {r['id']: r for r in responses}

    def seed(self, *markups):
        """Add items through the protocol; the first gets ID 000001"""
        self.session(*[run(i, 'add', {'markup': m})
                       for i, m in enumerate(markups)])

    def read(self, queue='tasks', state='todo'):
        path = self.dir / f"{queue}.{state}.psv"
        return path.read_text() if path.exists() else ''

    def todo(self, queue='tasks'):
        """The todo items' lines, without timing marks (the timer runs on
        the top item)"""
        return [' '.join(w for w in line.split() if not w.startswith('!'))
                for line in self.read(queue).splitlines()]

    # describe

    def test_describe(self):
        r = self.session({'jsonrpc': '2.0', 'id': 1, 'method': 'describe'})
        result = r[1]['result']
        self.assertEqual(result['app']['name'], 'busy')
        commands = {c['name']: c for c in result['commands']}
        self.assertNotIn('yes', commands['done']['inputs']['properties'])
        self.assertTrue(commands['done']['confirms'])
        self.assertFalse(commands['view']['confirms'])
        add = commands['add']['inputs']
        self.assertEqual(add['required'], ['markup'])
        self.assertEqual(add['properties']['queue']['default'], 'tasks')
        state = commands['view']['inputs']['properties']['state']
        self.assertEqual(state['enum'], ['done', 'todo', 'plan', 'multi'])
        for name in ('edit', 'manage', 'print'):
            self.assertTrue(commands[name]['interactive'], name)
        for name in ('add', 'view', 'done', 'delete'):
            self.assertFalse(commands[name]['interactive'], name)

    # add

    def test_add_missing_item_then_given(self):
        """Design note, section 7: add, with the item missing, then
        given"""
        r = self.session(run(1, 'add', {}),
                         run(2, 'add', {'markup': 'Phone mom'}))
        self.assertEqual(r[1]['result'], {
            'outcome': 'needs',
            'issues': [{'input': 'markup', 'problem': 'missing',
                        'message': 'Item'}],
            'messages': []})
        self.assertEqual(r[2]['result'], {
            'outcome': 'ok', 'result': None, 'status': 'Phone mom',
            'messages': []})
        self.assertEqual(self.todo(), ['?000001 Phone mom'])

    def test_add_missing_item_saves_nothing(self):
        self.session(run(1, 'add', {}))
        self.assertFalse((self.dir / 'tasks.todo.psv').exists())

    def test_add_pop_and_when(self):
        self.seed('a')
        r = self.session(run(1, 'add', {'markup': 'b', 'pop': True}),
                         run(2, 'add', {'markup': 'c', 'when': 'tomorrow'}))
        self.assertEqual(r[1]['result']['status'], 'b')
        self.assertEqual(r[2]['result']['status'], 'b')
        self.assertEqual(self.todo(), ['?000002 b', '?000001 a'])
        self.assertIn('c', self.read(state='plan'))

    def test_add_failure(self):
        r = self.session(run(1, 'add', {'markup': 'a', 'when': 'nope'}))
        error = r[1]['error']
        self.assertEqual(error['data']['phase'], 'execute')
        self.assertEqual(error['data']['type'], 'BusyError')
        self.assertIn("Invalid time 'nope'", error['message'])

    # view

    def test_view(self):
        self.seed('a', 'b #x')
        r = self.session(run(1, 'view'),
                         run(2, 'view', {'filter': ['x']}),
                         run(3, 'view', {'list': True}))
        self.assertEqual(r[1]['result']['result'], 'a\nb')
        self.assertEqual(r[2]['result']['result'], 'b')
        self.assertIn('1  a', r[3]['result']['result'])

    def test_view_invalid_choice(self):
        """Design note, section 7: an invalid choice"""
        r = self.session(run(3, 'view', {'state': 'later'}))
        self.assertEqual(r[3]['result'], {
            'outcome': 'needs',
            'issues': [{
                'input': 'state', 'problem': 'invalid',
                'message': "'later' is not one of done, todo, plan, multi",
                'choices': ['done', 'todo', 'plan', 'multi']}],
            'messages': []})

    def test_view_exclusive_formats(self):
        r = self.session(run(1, 'view', {'fixed': 'base', 'list': True}))
        issue = r[1]['result']['issues'][0]
        self.assertEqual(issue['input'], 'list')
        self.assertEqual(issue['problem'], 'invalid')

    # done

    def test_done_worked_example(self):
        """Design note, section 7: done by position, then done by ID,
        confirmed on resubmission"""
        self.seed('Phone mom', 'Review PR')
        confirm = {'input': None, 'problem': 'confirm',
                   'message': 'Done 1 item?', 'preview': 'Phone mom'}
        r = self.session(
            run(4, 'done'),
            run(5, 'done', {'filter': ['id:000001']}),
            run(6, 'done', {'filter': ['id:000001']}, confirm=True))
        self.assertEqual(r[4]['error'], {
            'code': INCOMPLETE,
            'message': 'Selected by position; resubmit with filter '
            '["id:000001"]',
            'data': {'issues': [confirm], 'messages': []}})
        self.assertEqual(r[5]['result'], {
            'outcome': 'needs', 'issues': [confirm], 'messages': []})
        self.assertEqual(r[6]['result'], {
            'outcome': 'ok', 'result': None, 'status': 'Review PR',
            'messages': []})
        self.assertEqual(self.todo(), ['?000002 Review PR'])
        self.assertIn('Phone mom', self.read(state='done'))

    def test_done_by_position_changes_nothing(self):
        self.seed('a !s202401010900', 'b')
        before = self.read()
        r = self.session(run(1, 'done', {'filter': ['2']}))
        self.assertEqual(r[1]['error']['code'], INCOMPLETE)
        self.assertIn('["id:000002"]', r[1]['error']['message'])
        self.assertEqual(self.read(), before)
        self.assertFalse((self.dir / 'tasks.done.psv').exists())

    def test_done_by_position_confirmed_up_front(self):
        """A positional request with confirm runs at once"""
        self.seed('a', 'b')
        r = self.session(run(1, 'done', {'filter': ['2']}, confirm=True))
        self.assertEqual(r[1]['result']['outcome'], 'ok')
        self.assertEqual(self.todo(), ['?000001 a'])

    def test_done_invalid_defer(self):
        self.seed('a')
        r = self.session(run(1, 'done', {'filter': ['id:000001'],
                                         'defer': 'nope'}))
        self.assertEqual(r[1]['result']['issues'], [
            {'input': 'defer', 'problem': 'invalid',
             'message': "Invalid time 'nope'", 'default': 'tomorrow'}])

    def test_done_nothing_selected(self):
        r = self.session(run(1, 'done'))
        self.assertEqual(r[1]['result']['outcome'], 'ok')

    # delete

    def test_delete_by_position(self):
        self.seed('a', 'b')
        r = self.session(run(1, 'delete'))
        error = r[1]['error']
        self.assertEqual(error['code'], INCOMPLETE)
        self.assertEqual(error['message'], 'Selected by position; resubmit '
                         'with filter ["id:000001"]')
        self.assertEqual(error['data']['issues'], [
            {'input': None, 'problem': 'confirm',
             'message': 'Delete 1 item?', 'preview': 'a'}])
        self.assertEqual(len(self.todo()), 2)

    def test_delete_by_id(self):
        self.seed('a', 'b #x', 'c #x')
        r = self.session(
            run(1, 'delete', {'filter': ['x']}),
            run(2, 'delete', {'filter': ['id:000002', 'id:000003']},
                confirm=True))
        self.assertEqual(r[1]['result']['issues'][0]['message'],
                         'Delete 2 items?')
        self.assertEqual(r[2]['result']['outcome'], 'ok')
        self.assertEqual(self.todo(), ['?000001 a'])

    # Interactive commands

    def test_interactive_commands_refused(self):
        self.seed('a')
        r = self.session(run(1, 'edit'), run(2, 'manage'), run(3, 'print'))
        for id, name in ((1, 'edit'), (2, 'manage'), (3, 'print')):
            self.assertEqual(r[id]['error']['code'], INTERACTIVE, name)
        self.assertEqual(self.todo(), ['?000001 a'])

    # The queue

    def test_queue(self):
        r = self.session(run(1, 'add', {'markup': 'Milk',
                                        'queue': 'shopping'}),
                         run(2, 'view', {'queue': 'shopping'}))
        self.assertEqual(r[2]['result']['result'], 'Milk')
        self.assertEqual(self.todo('shopping'), ['?000001 Milk'])

    def test_queue_empty_name_invalid(self):
        names = ('view', 'done', 'defer', 'delete', 'activate')
        r = self.session(*[run(i, n, {'queue': ''})
                           for i, n in enumerate(names)])
        for id, name in enumerate(names):
            self.assertEqual(r[id]['result']['issues'], [
                {'input': 'queue', 'problem': 'invalid',
                 'message': 'A queue name is required'}], name)

    def test_queue_name_must_match_pattern(self):
        names = ('../escaped', 'a b.c', 'a/b', '.hidden', 'x.todo')
        r = self.session(*[run(i, 'add', {'markup': 'x', 'queue': n})
                           for i, n in enumerate(names)])
        for id, name in enumerate(names):
            self.assertEqual(r[id]['result']['issues'], [
                {'input': 'queue', 'problem': 'invalid',
                 'message': f"Invalid queue name '{name}': "
                 "letters, digits and hyphens only"}], name)
        self.assertEqual(list(self.dir.iterdir()), [])
        self.assertFalse((self.dir.parent / 'escaped.todo.psv').exists())

    def test_queue_name_with_hyphen_and_digits(self):
        r = self.session(run(1, 'add', {'markup': 'x', 'queue': 'Q-2'}),
                         run(2, 'queues'))
        self.assertEqual(r[1]['result']['outcome'], 'ok')
        self.assertIn('Q-2', r[2]['result']['result'])

    def test_queue_inactive_invalid(self):
        r = self.session(run(1, 'add', {'markup': 'a', 'queue': 'old'}),
                         queues={'old': False})
        self.assertEqual(r[1]['result']['issues'], [
            {'input': 'queue', 'problem': 'invalid',
             'message': 'Queue old is inactive'}])
        self.assertFalse((self.dir / 'old.todo.psv').exists())

    def test_queue_needs_a_value(self):
        r = self.session(run(1, 'view', {'queue': None}),
                         run(2, 'view', {'queue': True}))
        self.assertEqual(r[1]['result']['outcome'], 'ok')
        self.assertEqual(r[2]['result']['issues'][0]['problem'], 'invalid')
