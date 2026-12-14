"""The linter: module-level names, hook shape, packet return values."""

import json

import pytest

from phbot_kit import lint_main, lint_path, lint_paths, lint_source

GOOD = "tests/plugins/good_plugin.py"
BAD_NAMES = "tests/plugins/bad_names.py"
BAD_HOOKS = "tests/plugins/bad_hooks.py"


def codes(findings):
    return sorted({f.code for f in findings})


def test_the_good_plugin_is_clean():
    findings = lint_path(GOOD)
    assert [f.render(GOOD) for f in findings if f.severity != "info"] == []


def test_missing_and_non_literal_names():
    findings = lint_path(BAD_NAMES)
    found = codes(findings)
    assert "PK001" in found  # no pName
    assert "PK003" in found  # pVersion is a float, pAuthor an int
    assert "PK005" in found
    assert "PK006" in found  # pUrl is not a URL
    assert "PK020" in found  # QtBind.init('bad_names', ...)


def test_hook_name_typo_is_caught_with_a_suggestion():
    findings = lint_path(BAD_HOOKS)
    typo = [f for f in findings if f.code == "PK010"]
    assert typo and "handle_chat" in typo[0].message


def test_wrong_hook_arity():
    findings = lint_path(BAD_HOOKS)
    arity = [f for f in findings if f.code == "PK011"]
    assert len(arity) == 2  # event_loop(self) and handle_joymax(opcode)


def test_packet_hooks_that_can_return_none():
    findings = lint_path(BAD_HOOKS)
    returns = [f for f in findings if f.code == "PK012"]
    messages = " ".join(f.message for f in returns)
    assert "handle_joymax never returns" in messages
    assert "handle_silkroad has a bare return" in messages
    assert "handle_silkroad can fall off the end" in messages


def test_syntax_error_becomes_a_finding():
    findings = lint_source("def broken(:\n", filename="broken.py")
    assert findings[0].code == "PK000"


def test_directory_lint_covers_every_file():
    report = lint_paths(["tests/plugins"])
    assert len(report) == 3


def test_cli_exit_codes(capsys):
    assert lint_main([GOOD, "--quiet"]) == 0
    assert lint_main([BAD_HOOKS, "--quiet"]) == 1
    assert lint_main([GOOD, "--strict", "--quiet"]) == 0


def test_cli_json_output(capsys):
    assert lint_main([BAD_HOOKS, "--json"]) == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload["errors"] >= 3
    assert {f["code"] for f in payload["findings"]} >= {"PK010", "PK011", "PK012"}


def test_cli_ignore_hides_a_rule(capsys):
    lint_main([BAD_NAMES, "--json", "--ignore", "PK003"])
    payload = json.loads(capsys.readouterr().out)
    assert "PK003" not in {f["code"] for f in payload["findings"]}


def test_packet_hook_that_always_returns_bool_is_clean():
    source = (
        "pName='x'\npVersion='1.0.0'\n"
        "def handle_joymax(opcode, data):\n"
        "    if opcode == 1:\n"
        "        return False\n"
        "    return True\n"
    )
    assert [f for f in lint_source(source) if f.severity == "error"] == []
