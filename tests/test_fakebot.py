"""The fake phBot records what a plugin does and serves documented getters."""

from phbot_kit import CHAT_PARTY, FakeBot


def test_character_data_is_empty_before_login():
    bot = FakeBot()
    assert bot.get_character_data() is None
    assert bot.get_position() is None
    assert bot.in_game is False


def test_enter_world_then_load_character():
    bot = FakeBot()
    bot.enter_world()
    assert bot.in_game is True
    assert bot.get_character_data() is None
    bot.load_character(name="Tester", hp=123)
    data = bot.get_character_data()
    assert data["name"] == "Tester"
    assert data["hp"] == 123
    assert bot.get_position()["region"] == data["region"]


def test_getters_return_none_when_unset():
    bot = FakeBot()
    assert bot.get_party() is None
    assert bot.get_monsters() is None
    assert bot.get_inventory() is None
    assert bot.get_training_area() is None


def test_party_and_monsters_are_dicts_keyed_by_id():
    bot = FakeBot()
    bot.set_party({"name": "Alpha", "level": 90})
    bot.set_monsters({"name": "Mangyang", "hp": 54})
    assert bot.get_party()[1]["name"] == "Alpha"
    assert bot.get_monsters()[1]["hp"] == 54


def test_log_and_calls_are_recorded():
    bot = FakeBot()
    bot.log("hello")
    bot.start_bot()
    assert bot.log_text() == "hello"
    assert [c.name for c in bot.calls] == ["log", "start_bot"]
    assert bot.bot_running is True


def test_fail_calls_makes_actions_fail():
    bot = FakeBot()
    bot.fail_calls.append("start_bot")
    assert bot.start_bot() is False
    assert bot.bot_running is False


def test_chat_is_recorded_with_channel_and_recipient():
    bot = FakeBot()
    assert bot.send_chat("party", "pong") is True
    bot.send_chat("private", "psst", "Alpha")
    assert bot.chats[0].channel == "party"
    assert bot.chats[0].text == "pong"
    assert bot.chats[1].to == "Alpha"


def test_injection_records_opcode_and_bytes():
    bot = FakeBot()
    bot.inject_joymax(0x704F, b"\x04", False)
    assert bot.injections[0].target == "joymax"
    assert bot.injections[0].opcode == 0x704F
    assert bot.injections[0].data == b"\x04"


def test_reset_keeps_configuration():
    bot = FakeBot()
    bot.load_character(name="Keep")
    bot.log("gone")
    bot.reset()
    assert bot.log_lines == []
    assert bot.get_character_data()["name"] == "Keep"


def test_chat_type_constant_matches_the_documented_number():
    assert CHAT_PARTY == 4
