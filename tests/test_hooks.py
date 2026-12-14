"""Calling hooks by hand, including the packet return contract."""

import pytest

from phbot_kit import CHAT_PARTY, HookContractError


@pytest.fixture
def plugin(phbot_harness):
    return phbot_harness.load("tests/plugins/good_plugin.py")


def test_joined_game_runs_before_character_data_exists(phbot_harness, plugin):
    phbot_harness.joined_game({"name": "Tester"})
    # The docs say no character data is loaded when joined_game fires, so the
    # plugin cannot read the name yet - a classic source of plugin bugs.
    phbot_harness.assert_logged("joined nobody")
    assert phbot_harness.bot.get_character_data()["name"] == "Tester"
    phbot_harness.tick(4)
    phbot_harness.assert_logged("tick 4 hp 32207")


def test_chat_hook_is_quiet_until_the_checkbox_is_ticked(phbot_harness, plugin):
    phbot_harness.chat("ping", CHAT_PARTY, "Alpha")
    assert phbot_harness.chats == []


def test_chat_hook_replies_when_enabled(phbot_harness, plugin):
    plugin.module.cbxEnabled_clicked(True)
    phbot_harness.chat("ping", CHAT_PARTY, "Alpha")
    phbot_harness.assert_chat("pong", "party")


def test_plugin_skips_its_own_message_when_it_comes_back(phbot_harness, plugin):
    plugin.module.cbxEnabled_clicked(True)
    phbot_harness.chat("ping", CHAT_PARTY, "Alpha")
    phbot_harness.chat("pong", CHAT_PARTY, "FakeChar")
    assert len(phbot_harness.chats) == 1


def test_chat_type_is_passed_through(phbot_harness, plugin):
    plugin.module.cbxEnabled_clicked(True)
    phbot_harness.chat("ping", 1, "Alpha")  # general chat, not party
    assert phbot_harness.chats == []


def test_packet_hooks_report_forwarding(phbot_harness, plugin):
    kept = phbot_harness.packet_joymax(0x1234, b"\x00\x01")
    dropped = phbot_harness.packet_joymax(0x0BAD, b"")
    assert kept.forwarded is True
    assert dropped.forwarded is False
    assert phbot_harness.packet_silkroad(0x7001).forwarded is True


def test_packet_data_arrives_as_bytes_like(phbot_harness, plugin):
    seen = {}

    def capture(opcode, data):
        seen["opcode"] = opcode
        seen["data"] = bytes(data)
        return True

    plugin.module.handle_joymax = capture
    phbot_harness.packet_joymax(0x0042, b"\x01\x02")
    assert seen == {"opcode": 0x0042, "data": b"\x01\x02"}


def test_tick_counts_event_loop_calls(phbot_harness, plugin):
    phbot_harness.tick(4)
    assert plugin.module.ticks == 4
    phbot_harness.assert_logged("tick 4 hp")


def test_script_command_gets_the_whole_line_and_returns_sleep_ms(phbot_harness, plugin):
    result = phbot_harness.script_command("pksay", ["pksay", "party", "hello", "there"])
    assert result == 0
    phbot_harness.assert_chat("hello,there", "party")


def test_script_command_with_too_few_arguments_logs_usage(phbot_harness, plugin):
    assert phbot_harness.script_command("pksay", ["pksay"]) == 0
    phbot_harness.assert_logged("pksay usage")


def test_packet_hook_returning_none_is_a_contract_error(phbot_harness, plugin):
    def sloppy(opcode, data):
        pass

    plugin.module.handle_joymax = sloppy
    with pytest.raises(HookContractError) as info:
        phbot_harness.packet_joymax(0x1)
    assert "None" in str(info.value)
    assert len(phbot_harness.contract_violations) == 1


def test_contract_violation_can_be_recorded_instead_of_raised(phbot_harness, plugin):
    phbot_harness.strict = False
    plugin.module.handle_joymax = lambda opcode, data: None
    result = phbot_harness.packet_joymax(0x1)
    assert result.forwarded is None
    assert len(phbot_harness.contract_violations) == 1
    with pytest.raises(AssertionError):
        phbot_harness.assert_no_contract_violations()


def test_finished_hook_runs_on_unload(phbot_harness):
    phbot_harness.load_source(
        "from phBot import *\npName='x'\npVersion='1.0'\ndef finished():\n    log('closing')\n",
        filename="closer.py",
    )
    phbot_harness.finished()
    phbot_harness.assert_logged("closing")


def test_character_listing_passes_the_name_list(phbot_harness):
    seen = {}
    phbot_harness.load_source(
        "from phBot import *\npName='x'\npVersion='1.0'\ndef character_listing(args):\n    log('chars ' + ','.join(args))\n",
        filename="lister.py",
    )
    phbot_harness.character_listing(["Alpha", "*Deleted"])
    phbot_harness.assert_logged("chars Alpha,*Deleted")
