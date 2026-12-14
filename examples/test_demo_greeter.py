"""How a plugin author tests examples/demo_greeter.py with the kit.

Run from the repository root: ``python -m pytest examples``.
"""

import pytest

from phbot_kit import CHAT_PARTY, lint_path


@pytest.fixture
def plugin(load_plugin):
    return load_plugin("examples/demo_greeter.py")


def test_plugin_loads_and_reports_itself(plugin, phbot_harness):
    assert plugin.pName == "demoGreeter"
    assert plugin.pVersion == "1.0.0"
    phbot_harness.assert_logged("Plugin: demoGreeter v1.0.0 loaded")


def test_greeting_waits_for_character_data(plugin, simulator, phbot_harness):
    plugin.module.cbxGreet_clicked(True)
    simulator.joined_game({"name": "Tester"})
    assert phbot_harness.chats == []  # joined_game has no character data yet
    simulator.tick(1)
    phbot_harness.assert_chat("Welcome, Tester!", "party")


def test_greeting_is_sent_once_per_login(plugin, simulator, phbot_harness):
    plugin.module.cbxGreet_clicked(True)
    simulator.joined_game({"name": "Tester"})
    simulator.tick(5)
    simulator.joined_game({"name": "Tester"})
    simulator.tick(5)
    assert len(phbot_harness.chats) == 2  # one per login, not one per tick


def test_greeting_stays_off_until_the_box_is_ticked(plugin, simulator, phbot_harness):
    simulator.joined_game({"name": "Tester"})
    simulator.tick(3)
    assert phbot_harness.chats == []


def test_answers_hi_in_party_chat(plugin, simulator, phbot_harness):
    simulator.chat("HI", CHAT_PARTY, "Alpha")
    phbot_harness.assert_chat("hello Alpha", "party")


def test_packet_hook_forwards_everything(plugin, simulator):
    result = simulator.packet_joymax(0x1234, b"\x00")
    assert result.forwarded is True


def test_script_command_returns_zero(plugin, phbot_harness):
    assert phbot_harness.script_command("greet", ["greet", "party"]) == 0
    phbot_harness.assert_chat("greetings from the script", "party")


def test_the_demo_plugin_passes_the_linter():
    assert [f for f in lint_path("examples/demo_greeter.py") if f.severity != "info"] == []
