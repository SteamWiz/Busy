# Commands

## List of commands

Output commands:

- `describe` provides the full BusyML markup
- `simple` includes less detail than `describe`
- `list` is like `describe` but with sequence numbers
- `view` outputs specific fields - for now only the `val` fields
- `dump` outputs items as YAML with same filtering as view command
- `queues` lists the queues that have any `todo` or `plan` items (see [Listing queues](#listing-queues))
- `tags` to lists tags from a queue

Commands that make changes:

- `add` adds a new item
- `done` marks an item as 'done' and gives the option of iterating - "done for today"
- `defer` puts a task or set of items on the plan for a future date
- `pop` moves a task or set of items to the top of a queue - "pop it to the top"
- `drop` moves a task or set of items to the bottom of a queue - "drop it to the bottom"
- `pick` moves one random item from the filtered set to the top of the queue - "pick one for me"
- `pop1` moves the topmost matching item from the filtered set to the top of the queue
- `delete` permanently removes a task or set of items from a queue
- `edit` opens a text editor to edit items - the default is to edit only the top item
- `manage` is the same as `edit`, but defaults to edit the whole collection
- `activate` finds everything planned for today and adds it to the list - "activate my day"
- `update` modifies fields on a filtered set of items (e.g. add tags)

## Common options

- filters to designate items to be acted upon, using sequence numbers or tags
- the `add` command requires markup of the new item instead of filters
- `--queue` (`-q`) followed by the name of a queue, if not the default `tasks` queue; a queue name may contain only letters, digits and hyphens, and any other name is refused (see [Alternate queues](#alternate-queues))
- `--help` to find out which options apply
- `--yes` (`-y`) to skip confirmation of any command that requires it (`done`, `defer`, `delete` and `activate`)
- `--state` to work on Items of a different state (`todo`, `plan`, `done`)
- `--when` applies to the `defer` and `add` commands
- `--defer` applies to the `done` command
- `--fields` and `--unique` apply to the `view` command
- `--add-tag` applies to the `update` command (may be specified multiple times)
- `--remove-tag` applies to the `update` command (may be specified multiple times)
- `--set-val` applies to the `update` command (may be specified multiple times)

## Default item designations

For the most part, commands that accept item designations default to only act on the top item in the queue. The exceptions are:

- `list` and `manage` default to handle the entire collection
- `pop` defaults to pop the last item in the collection to the top
- `activate` defaults to activate `plan` items for today (more on that below)
- `add` adds to the bottom of the `todo` queue

## Alternate queues

Busy will manage any number of queues, which are entirely separate sets of items. For example, you might have a `shopping` queue for items to buy at the store, and a `movies` queue for films you'd like to watch. The default queue is called `tasks`.

To designate an alternate queue, use the `--queue` or `-q` option, followed by the name of the queue. For example:

```
busy add --queue shopping "Skimmed Milk"
busy list -q movies
```

A queue name may contain only letters, digits and hyphens, such as `shopping`, `Work2` or `to-read`. Any other name is refused: for example, `my_queue` (underscore), `work.notes` (dot) or a name with a space gets an error like `Invalid queue name 'my_queue': letters, digits and hyphens only`, and nothing is read or written. Use a hyphen instead, as in `my-queue` or `work-notes`.

The option always takes a queue name; `-q` on its own is an error. A queue that's blocked in the [configuration](system.md) (`active: false`) can't be used.

### Listing queues

`busy queues` lists the names of the queues in use, one per line. It leaves out inactive queues: a queue is inactive when it has no items in the `todo` or `plan` states. Items in other states, such as `done`, don't count, so a queue that only has `done` items isn't listed.

There's no command to mark a queue inactive; it follows from what's in the queue. For example, after `busy delete -q myqueue 1-` removes all its todos, `myqueue` is no longer listed unless it has planned items. Nothing is deleted: the queue's files, including its `done` items, stay as they are, and you can still use it with `-q`. Adding an item to it (for example `busy add -q myqueue "Next thing"`) makes it active again, and `busy queues` lists it again.

This is separate from blocking a queue in the [configuration](system.md) (`active: false`), which stops it from being used at all.

## Running a command

Busy always needs a command: to see the top item, type `busy simple`. Running `busy` with no command doesn't show anything; it starts Busy's app protocol (below).

If a command needs something you didn't give it, such as the item for `add` or the date for `defer`, Busy asks for it when you're at a terminal. Commands that change items, such as `done` and `delete`, show the items and ask you to confirm; `--yes` skips that. When Busy isn't run from a terminal (in a script, for example), it can't ask, so it prints what's missing to stderr and exits with status 2 without changing anything.

The `edit`, `manage` and `print` commands open an editor or a PDF viewer, so they only work from a terminal.

## The app protocol

Started with no command, as in `busy` or `busy --config ~/work/.busy.yml`, Busy reads requests from stdin and writes responses to stdout, one JSON object per line, until stdin is closed. This is the WizLib app protocol, which lets other programs run Busy's commands. A `describe` request lists the commands and their inputs, and a `run` request runs one command:

```
{"jsonrpc": "2.0", "id": 1, "method": "run", "params": {"command": "add", "inputs": {"markup": "Phone mom"}}}
```

Through the protocol, a command that needs more (a missing input, or a confirmation) changes nothing and says what it needs, so the request can be sent again with it. Items selected by sequence number, or by default (the top item), may move before a request is sent again, so such a request gets an error that names the items' IDs instead, to send again with `id:` filters (see [filtering](filtering.md)). The `edit`, `manage` and `print` commands aren't available through the protocol.

## Ready to get busy?

Learn about [Filtering and Selection](filtering.md)
