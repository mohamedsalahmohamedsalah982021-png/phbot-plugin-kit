# What a reviewer outside Silkroad can judge

This package is for a niche most reviewers have never touched. That is fine:
almost everything here is checkable without knowing the game.

## Checkable in ten minutes

1. **It runs.** `pip install -e ".[dev]" && python -m pytest` - 65 tests, no
   network, no game, no phBot install. The captured run is in `proof/`.
2. **It is honest about its sources.** `docs/api-grounding.md` maps every fake
   function and hook to a URL and marks the three claims that come from
   third-party write-ups rather than official docs.
3. **The fakes are boring on purpose.** Open `src/phbot_kit/fakebot.py`: every
   method is a recorded stub with a docstring pointing at the documented
   behaviour. No protocol code, no opcodes, no game data.
4. **The contract is enforced, not assumed.** `handle_joymax`/`handle_silkroad`
   must return `True`/`False`; the harness raises `HookContractError` otherwise
   and the linter reports PK012. The docs describe only those two values.
5. **The linter has tests for both directions.** `tests/test_lint.py` checks
   that a clean plugin is clean and that each rule fires on a plugin built to
   break it (`tests/plugins/bad_names.py`, `bad_hooks.py`).
6. **Isolation is tested.** `tests/test_loader.py` checks that the fake modules
   are removed from `sys.modules` when the harness closes and that a pre-existing
   `phBot` module is restored.
7. **CI is real.** `.github/workflows/ci.yml` installs the package, runs the
   suite and lints the examples on three Python versions.

## Checkable with a little patience

- **Test design.** Do the tests assert behaviour or implementation? Most assert
  what a plugin did (chat sent, packet forwarded, log line written), which is
  what a plugin author cares about.
- **Error messages.** A failure prints the hook, the value returned and the
  plugin that returned it; `HookSimulator.summary()` prints the whole timeline.
- **Scope discipline.** Search the tree for `opcode`, `packet`, `socket`,
  `requests`, `urllib`: the only hits are docstrings and test fixtures passing
  opaque bytes.

## Not checkable without the game

- Whether a plugin behaves correctly in game: timing, packet ordering, whether
  a QtBind method exists on the user's phBot build.
- Whether the real bot's undocumented behaviour matches the kit's strictness
  (the `None` return case).
- Whether the plugin's Python stays compatible with phBot's interpreter version.

## Questions a reviewer should ask

- Does the fake return `None` where the docs say a getter can be empty, or does
  it return a convenient dict? (It returns `None`; see `test_getters_return_none_when_unset`.)
- Does `joined_game` model the documented "no character data yet" gap? (Yes;
  `test_joined_game_runs_before_character_data_exists`.)
- Can a plugin pass the linter and still be wrong? (Yes - the linter is static
  and checks names, arity and returns, not behaviour.)
