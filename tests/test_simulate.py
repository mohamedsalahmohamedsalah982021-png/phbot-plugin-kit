"""The hook simulator plays a timeline and keeps the results."""

import pytest

from phbot_kit import CHAT_PARTY, HookSimulator


@pytest.fixture
def session(phbot_harness):
    phbot_harness.load("tests/plugins/good_plugin.py")
    return HookSimulator(phbot_harness)


def test_play_runs_steps_in_order(session):
    session.harness.plugin.module.cbxEnabled_clicked(True)
    results = session.play(
        [
            ("joined_game",),
            ("tick", 2),
            ("chat", "ping", CHAT_PARTY, "Alpha"),
            ("packet_joymax", 0x0BAD, b""),
        ]
    )
    assert [r.hook for r in results] == [
        "joined_game",
        "event_loop",
        "event_loop",
        "handle_chat",
        "handle_joymax",
    ]


def test_dropped_packets_lists_only_false_returns(session):
    session.packet_joymax(0x1)
    session.packet_joymax(0x0BAD)
    session.packet_silkroad(0x2)
    dropped = session.dropped_packets()
    assert len(dropped) == 1
    assert dropped[0].forwarded is False


def test_summary_is_a_readable_trace(session):
    session.joined_game()
    session.packet_joymax(0x1)
    text = session.summary()
    assert "joined_game" in text
    assert "handle_joymax forwarded=True" in text


def test_string_steps_and_callables_work(session):
    results = session.play(["joined_game", lambda: session.tick(1)])
    assert len(results) == 2


def test_unknown_step_raises(session):
    with pytest.raises(AttributeError):
        session.play([("no_such_hook",)])
