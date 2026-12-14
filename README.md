# phbot-plugin-kit

Run and test a [phBot](https://phbot.org/) plugin without phBot and without the game.

phBot loads a plugin as a single Python file, hands it two modules (`phBot` and
`QtBind`) and calls functions in that file by name: a packet arrives, a chat line
lands, 500 ms pass. This package gives a plugin those two modules as fakes, loads
the plugin the way phBot does, and lets a test fire each hook by hand and read
what the plugin did. It also ships a linter for the things phBot silently
ignores: a misspelled module-level name, a hook with the wrong arguments, a
packet hook that returns `None`.

Nothing here talks to a game client, a server or an account. It is a test
harness, not a bot.

## What it does

- **Fake `phBot` and `QtBind`.** Every function on the fake is one from the
  published plugin API, with the documented arguments and return shape. Calls
  are recorded: log lines, chat messages, injected packets, scripts started,
  widgets created.
- **A loader** that reads a plugin file and executes it under a unique module
  name, with the fakes installed in `sys.modules` only while the harness is open.
- **pytest fixtures**: `fake_phbot`, `fake_qtbind`, `phbot_harness`,
  `load_plugin`, `simulator`, `plugin_lint`, `plugin_source`.
- **A hook simulator** for the four hooks most plugin bugs live in: packet,
  chat, `event_loop` tick and `joined_game`.
- **A linter** (`python -m phbot_kit.lint`) for module-level plugin names, hook
  names and arity, and packet-hook return values.
- **A CI example** in `.github/workflows/ci.yml`.

## What it does not do

- No game client, no packet layouts, no opcode table, no protocol code. A packet
  in a test is the bytes you pass; the kit only hands them over and records the
  hook's return value.
- No automation: no routes, no combat, no trade logic, no scheduling.
- It does not run phBot and cannot prove a plugin works in game. It proves the
  plugin's own logic and its contract with the plugin API.
- No network access and no writes outside the temp directory a test gives it.

## Install

```bash
pip install -e ".[dev]"     # from a checkout of this folder
python -m pytest            # 65 tests
```

The kit needs Python 3.8 or newer on the machine running the tests. phBot's own
plugin interpreter is older (the docs mention Python 3.4/3.8), so keep the
*plugin* itself compatible with that; the kit never runs inside phBot.

## Quick start

A plugin, `examples/demo_greeter.py`, greets the party once per login:

```python
from phBot import *
import QtBind

pName = 'demoGreeter'
pVersion = '1.0.0'

gui = QtBind.init(__name__, pName)
cbxGreet = QtBind.createCheckBox(gui, 'cbxGreet_clicked', 'Greet on login', 10, 40)

def cbxGreet_clicked(checked):
    global enabled
    enabled = bool(checked)

def joined_game():
    log('character selected')

def event_loop():
    # joined_game runs before character data exists, so greet on a later tick
    ...

def handle_joymax(opcode, data):
    return True
```

A test for it, copied from `examples/test_demo_greeter.py`:

```python
def test_greeting_waits_for_character_data(plugin, simulator, phbot_harness):
    plugin.module.cbxGreet_clicked(True)
    simulator.joined_game({"name": "Tester"})
    assert phbot_harness.chats == []  # joined_game has no character data yet
    simulator.tick(1)
    phbot_harness.assert_chat("Welcome, Tester!", "party")
```

That test is real and it runs. From a checkout of this folder:

```
$ python -m pip install -e ".[dev]"
$ python -m pytest
.................................................................        [100%]
65 passed in 0.10s
```

`python -m pytest examples` runs just the two example files.

## Fixtures

| Fixture | What you get |
| --- | --- |
| `fake_phbot` | A `FakeBot`: recorded log lines, chats, injections, calls; settable character, party, monsters, inventory. |
| `fake_qtbind` | A `FakeQtBind`: gui handles, widgets, callbacks, plus `click`, `check` and `type_text` helpers. |
| `phbot_harness` | An open `PluginHarness` with the fake modules installed. Load plugins, call hooks, assert. |
| `load_plugin` | `load_plugin("path.py")` or `load_plugin(source_text, filename="x.py")`. |
| `simulator` | A `HookSimulator` bound to the open harness. |
| `plugin_lint` | `plugin_lint(source)` returns lint findings. |
| `plugin_source` | Writes source to a temp file and returns the path. |

The harness also works without pytest:

```python
from phbot_kit import PluginHarness, CHAT_PARTY

with PluginHarness() as harness:
    harness.load("Plugins/my_plugin.py")
    harness.joined_game({"name": "Tester"})
    harness.tick(3)
    harness.chat("ping", CHAT_PARTY, "Alpha")
    assert harness.chats[-1].text == "pong"
```

## The hook simulator

`HookSimulator` plays a timeline and keeps every result:

```python
sim.joined_game()                       # character selected
sim.tick(4)                             # four event_loop calls (2 seconds)
sim.chat("ping", CHAT_PARTY, "Alpha")   # handle_chat
sim.packet_joymax(0x1234, b"\x00\x01")  # handle_joymax -> result.forwarded
sim.event(7, "")                        # handle_event
sim.teleported()
sim.play([("joined_game",), ("tick", 3), ("chat", "ping", 4, "Alpha")])
sim.dropped_packets()                   # packet results that returned False
sim.summary()                           # one line per event, for failures
```

`joined_game` is modelled the way the docs describe it: no character data is
loaded when the hook runs. `sim.joined_game({"name": "Tester"})` loads the data
after the hook returns, so a plugin that reads `get_character_data()` there gets
nothing, exactly as in game.

## The linter

```bash
python -m phbot_kit.lint Plugins/my_plugin.py
python -m phbot_kit.lint Plugins/ --json
python -m phbot_kit.lint Plugins/ --select PK012 --strict
```

Exit code 0 when clean, 1 when it finds an error (or a warning with
`--strict`), 2 on a usage error.

A real run over the example plugin and the good fixture:

```
$ python -m phbot_kit.lint examples/demo_greeter.py tests/plugins/good_plugin.py

2 file(s) checked: 0 error(s), 0 warning(s) - clean
```

And over `tests/plugins/bad_hooks.py`, a plugin written to break the rules:

```
$ python -m phbot_kit.lint tests/plugins/bad_hooks.py
tests/plugins/bad_hooks.py:12: PK010 error 'handel_chat' is close to the hook 'handle_chat'
    hint: Function name looks like a misspelled hook, so phBot will never call it.
tests/plugins/bad_hooks.py:16: PK011 error event_loop takes 1 positional parameter(s), phBot passes 0
    hint: Hook has the wrong number of parameters.
tests/plugins/bad_hooks.py:20: PK011 error handle_joymax takes 1 positional parameter(s), phBot passes 2
    hint: Hook has the wrong number of parameters.
tests/plugins/bad_hooks.py:20: PK012 error handle_joymax never returns, so phBot receives None
    hint: A packet hook can return None. The docs describe True/False only.
tests/plugins/bad_hooks.py:26: PK012 error handle_silkroad has a bare return
    hint: A packet hook can return None. The docs describe True/False only.
tests/plugins/bad_hooks.py:29: PK012 error handle_silkroad can fall off the end and return None
    hint: A packet hook can return None. The docs describe True/False only.

1 file(s) checked: 6 error(s), 0 warning(s)
```

| Code | Severity | Check |
| --- | --- | --- |
| PK001 | error | `pName` missing |
| PK002 | error | `pVersion` missing |
| PK003 | error | `pName`/`pVersion` not a literal string |
| PK004 | warning | `pVersion` not `major.minor[.patch]` |
| PK005 | warning | `pAuthor`/`pUrl` not a literal string |
| PK006 | warning | `pUrl` not an http(s) URL |
| PK010 | error | function name close to a hook name (a typo phBot would never call) |
| PK011 | error | hook takes the wrong number of parameters |
| PK012 | error | a packet hook can return `None` |
| PK013 | info | a packet hook returns a name or call, so it cannot be checked statically |
| PK020 | error | `QtBind.init`'s first argument is not `__name__` |
| PK021 | warning | `QtBind.init` called more than once at module level |

The return-value rule exists because the docs describe only `True`/`False` for
`handle_joymax`/`handle_silkroad`, and the plugin write-ups record that a hook
which falls off the end returns `None` and nobody knows what phBot does with it.
The kit refuses to guess: the linter flags it, and at runtime the harness raises
`HookContractError` (or records a violation with `strict=False`).

## CI

`.github/workflows/ci.yml` runs the tests and lints the example plugins on
Python 3.8, 3.10 and 3.12. To use it in a plugin repository, copy the workflow
and point the last step at your `Plugins/` folder.

## Grounding

Every fake function, hook name and rule comes from the published phBot plugin
documentation or from a plugin write-up that reads the live source. The table in
[docs/api-grounding.md](docs/api-grounding.md) lists each claim, its source URL
and the date it was checked (14 Dec 2026).

## Three claims that are not in the official docs

Three things this kit relies on are not written down in phBot's own plugin
documentation. They come from public plugins and write-ups instead. They are
listed here plainly, because a user of the kit is entitled to know which parts
of its behaviour rest on convention rather than a documented contract:

1. **`pName`/`pVersion` are a convention, not an API.** Every public plugin sets
   these two module-level names and the plugin lists and updaters read them, but
   no page of the official GitBook says so. The kit treats them as required
   (linter PK001-PK004) because the surrounding ecosystem depends on them. If a
   future phBot release changed that, the linter would be wrong before the code
   was.
2. **What phBot does when a packet hook returns `None` is unknown.** The docs say
   `handle_joymax`/`handle_silkroad` return `True` to keep a packet and `False`
   to drop it; a hook that falls off the end returns `None`, and no source says
   what happens then. The kit refuses to guess: it treats `None` as a contract
   violation, raising `HookContractError` at runtime and reporting PK012.
3. **Chat type numbers come from a write-up, not the docs.** The mapping used
   here (`1` all, `2` private, `3` guild, `4` party, `5` global, `6` note,
   `7` stall, `11` union) is from a plugin write-up that reads live plugin
   source. `phBotChat.Party` and friends are documented; the numbers behind them
   are not.

Everything else the kit fakes is on a documented page, and
[docs/api-grounding.md](docs/api-grounding.md) gives the URL for each one.

## Limits

- The fake is a stub, not a simulator of the game: it returns what a test sets,
  and `None` where the docs say a getter can be empty.
- Threading is not modelled. `event_loop` runs on phBot's thread in game; here
  it runs inline, so the kit cannot catch a blocking call.
- `QtBind` is a superset of what any one phBot build exposes; the write-ups note
  that some methods are missing on some builds. A plugin that uses `getattr` to
  guard a missing method still needs a real build to confirm it.
- The kit cannot tell you whether a plugin behaves correctly in game, only
  whether its logic and its API contract hold.

## What a reviewer outside Silkroad can judge

A reviewer who has never played Silkroad can still check most of what matters
here: packaging, test design, contract discipline and honesty about limits.
[docs/reviewer-checklist.md](docs/reviewer-checklist.md) lists what is
checkable and what is not.

## Layout

```
src/phbot_kit/      fakebot.py  fakeqt.py  loader.py  harness.py
                    simulate.py lint.py     pytest_plugin.py
tests/              the kit's own tests, plus good and broken plugin fixtures
examples/           demo_greeter.py and the tests that show the workflow
docs/               api-grounding.md, reviewer-checklist.md
.github/workflows/  ci.yml
proof/              the captured test and lint run
```

## License

MIT. phBot itself is commercial software by ProjectHax; this package contains no
phBot code and no game code.
