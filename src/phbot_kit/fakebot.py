"""A fake ``phBot`` module surface.

The fake records what a plugin does and returns data you set on it. It never
speaks to a game client, a server or a socket. Every method name, argument and
return shape below is taken from the documented plugin API
(https://plugins.phbot.org/phbot-api/); see docs/api-grounding.md for the
source of each one.
"""

from __future__ import annotations

import types
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

#: Chat type numbers passed to ``handle_chat``. The mapping is the one the
#: phBot plugin write-up records from xControl; the server sends the number.
CHAT_ALL = 1
CHAT_PRIVATE = 2
CHAT_GUILD = 3
CHAT_PARTY = 4
CHAT_GLOBAL = 5
CHAT_NOTE = 6
CHAT_STALL = 7
CHAT_UNION = 11

CHAT_TYPES = {
    CHAT_ALL: "all",
    CHAT_PRIVATE: "private",
    CHAT_GUILD: "guild",
    CHAT_PARTY: "party",
    CHAT_GLOBAL: "global",
    CHAT_NOTE: "note",
    CHAT_STALL: "stall",
    CHAT_UNION: "union",
}

#: Event ids passed to ``handle_event``, from the Events page of the API docs.
EVENT_UNIQUE_SPAWN = 0
EVENT_HUNTER_SPAWN = 1
EVENT_THIEF_SPAWN = 2
EVENT_TRANSPORT_DIED = 3
EVENT_PLAYER_ATTACKING = 4
EVENT_RARE_DROP = 5
EVENT_ITEM_DROP = 6
EVENT_DIED = 7
EVENT_ALCHEMY_FINISHED = 8
EVENT_GM_SPAWNED = 9
EVENT_LEVEL_UP = 10

#: Shape of ``get_character_data()``, with the documented keys and sample
#: values from the Character page.
DEFAULT_CHARACTER: Dict[str, Any] = {
    "server": "FakeServer",
    "name": "FakeChar",
    "model": 1907,
    "guild": "",
    "job_name": "",
    "region": 25000,
    "x": 6428.0,
    "y": 1086.0,
    "z": -32.0,
    "hp": 32207,
    "mp": 8744,
    "hp_max": 32207,
    "mp_max": 8744,
    "level": 110,
    "dead": False,
    "gold": 1000,
    "current_exp": 0,
    "max_exp": 100,
    "sp": 0,
    "job_current_exp": 0,
    "job_max_exp": 0,
    "player_id": 1,
    "account_id": 1,
    "locale": 22,
    "exp_ratio": 1.0,
}


@dataclass(frozen=True)
class ChatMessage:
    """One message a plugin asked phBot to send."""

    channel: str
    text: str
    to: Optional[str] = None

    def __str__(self) -> str:  # pragma: no cover - convenience only
        if self.to:
            return "%s(%s): %s" % (self.channel, self.to, self.text)
        return "%s: %s" % (self.channel, self.text)


@dataclass(frozen=True)
class Injection:
    """One packet a plugin asked phBot to send."""

    target: str
    opcode: int
    data: bytes
    encrypted: bool


@dataclass(frozen=True)
class Call:
    """A recorded call to a fake phBot function."""

    name: str
    args: Tuple[Any, ...]
    kwargs: Dict[str, Any]


@dataclass
class FakeBot:
    """Records plugin activity and serves the documented getters.

    Set the data a test needs with the ``set_*`` helpers or by assigning the
    attributes directly. Getters return ``None`` when the matching attribute is
    unset, which is what the real bot does before login.
    """

    version: str = "21.1.9-fake"
    config_dir: str = "/fake/phBot/Config/"
    log_dir: str = "/fake/phBot/Log/"
    config_path: Optional[str] = "/fake/phBot/Config/FakeChar.json"
    profile: str = ""
    character: Optional[Dict[str, Any]] = None
    position: Optional[Dict[str, float]] = None
    party: Optional[Dict[int, Dict[str, Any]]] = None
    monsters: Optional[Dict[int, Dict[str, Any]]] = None
    inventory: Optional[Dict[str, Any]] = None
    pets: Optional[Dict[int, Dict[str, Any]]] = None
    guild: Optional[Dict[str, Any]] = None
    training_area: Optional[Dict[str, Any]] = None
    in_game: bool = False

    log_lines: List[str] = field(default_factory=list)
    chats: List[ChatMessage] = field(default_factory=list)
    injections: List[Injection] = field(default_factory=list)
    calls: List[Call] = field(default_factory=list)
    scripts: List[str] = field(default_factory=list)
    notifications: List[Tuple[str, str]] = field(default_factory=list)
    bot_running: bool = False
    #: Results of the functions documented as returning True/False. A test can
    #: make a call fail by putting the function name in ``fail_calls``.
    fail_calls: List[str] = field(default_factory=list)

    # -- recording helpers -------------------------------------------------
    def _record(self, name: str, *args: Any, **kwargs: Any) -> None:
        self.calls.append(Call(name, args, kwargs))

    def calls_to(self, name: str) -> List[Call]:
        """Every recorded call to ``name``."""
        return [c for c in self.calls if c.name == name]

    def log_text(self) -> str:
        """All log lines joined with newlines."""
        return "\n".join(self.log_lines)

    def reset(self) -> None:
        """Clear what was recorded, keep the configured data."""
        self.log_lines.clear()
        self.chats.clear()
        self.injections.clear()
        self.calls.clear()
        self.scripts.clear()
        self.notifications.clear()

    # -- world state -------------------------------------------------------
    def enter_world(self, character: Optional[Dict[str, Any]] = None) -> None:
        """Mark the character as in game.

        phBot calls ``joined_game`` before any character data is loaded, so by
        default the character stays empty until ``load_character`` runs.
        """
        self.in_game = True
        self.character = dict(character) if character is not None else None

    def load_character(self, **overrides: Any) -> Dict[str, Any]:
        """Load the default character with optional overrides."""
        data = dict(DEFAULT_CHARACTER)
        data.update(overrides)
        self.character = data
        self.position = {"region": data["region"], "x": data["x"], "y": data["y"], "z": data.get("z", 0.0)}
        return data

    def leave_world(self) -> None:
        self.in_game = False
        self.character = None
        self.position = None

    def set_party(self, *members: Dict[str, Any]) -> None:
        self.party = {i + 1: dict(m) for i, m in enumerate(members)}

    def set_monsters(self, *monsters: Dict[str, Any]) -> None:
        self.monsters = {i + 1: dict(m) for i, m in enumerate(monsters)}

    def set_inventory(self, *items: Optional[Dict[str, Any]], size: int = 109) -> None:
        self.inventory = {"size": size, "gold": 0, "items": list(items)}

    # -- phBot API: log ----------------------------------------------------
    def log(self, text: Any) -> None:
        self._record("log", text)
        self.log_lines.append(str(text))

    # -- phBot API: getters ------------------------------------------------
    def get_character_data(self) -> Optional[Dict[str, Any]]:
        self._record("get_character_data")
        return dict(self.character) if self.character else None

    def get_position(self) -> Optional[Dict[str, float]]:
        self._record("get_position")
        return dict(self.position) if self.position else None

    def get_party(self) -> Optional[Dict[int, Dict[str, Any]]]:
        self._record("get_party")
        return self.party

    def get_monsters(self) -> Optional[Dict[int, Dict[str, Any]]]:
        self._record("get_monsters")
        return self.monsters

    def get_inventory(self) -> Optional[Dict[str, Any]]:
        self._record("get_inventory")
        return self.inventory

    def get_pets(self) -> Optional[Dict[int, Dict[str, Any]]]:
        self._record("get_pets")
        return self.pets

    def get_guild(self) -> Optional[Dict[str, Any]]:
        self._record("get_guild")
        return self.guild

    def get_academy(self) -> Any:
        self._record("get_academy")
        return None

    def get_quests(self) -> Any:
        self._record("get_quests")
        return None

    def get_drops(self) -> Any:
        self._record("get_drops")
        return None

    def get_taxi(self) -> Any:
        self._record("get_taxi")
        return None

    def get_client(self) -> Any:
        self._record("get_client")
        return None

    def get_skills(self) -> Any:
        self._record("get_skills")
        return None

    def get_active_skills(self) -> Any:
        self._record("get_active_skills")
        return None

    def get_mastery(self) -> Any:
        self._record("get_mastery")
        return None

    def get_item(self, model: int) -> Any:
        self._record("get_item", model)
        return None

    def get_item_string(self, name: str) -> Any:
        self._record("get_item_string", name)
        return None

    def get_monster(self, model: int) -> Any:
        self._record("get_monster", model)
        return None

    def get_monster_string(self, name: str) -> Any:
        self._record("get_monster_string", name)
        return None

    def get_skill(self, skill_id: int) -> Any:
        self._record("get_skill", skill_id)
        return None

    def get_zone_name(self, region: int) -> Any:
        self._record("get_zone_name", region)
        return None

    def get_locale(self) -> Any:
        self._record("get_locale")
        return 22

    def get_encoding(self) -> Any:
        self._record("get_encoding")
        return "cp1252"

    def get_teleport_data(self, source: str, destination: str) -> Any:
        self._record("get_teleport_data", source, destination)
        return None

    def get_version(self) -> str:
        self._record("get_version")
        return self.version

    def get_config_dir(self) -> str:
        self._record("get_config_dir")
        return self.config_dir

    def get_config_path(self) -> Optional[str]:
        self._record("get_config_path")
        return self.config_path

    def get_log_dir(self) -> str:
        self._record("get_log_dir")
        return self.log_dir

    def get_profile(self) -> Optional[str]:
        self._record("get_profile")
        return self.profile

    def set_profile(self, name: str) -> bool:
        self._record("set_profile", name)
        if "set_profile" in self.fail_calls:
            return False
        self.profile = name
        return True

    # -- phBot API: botting ------------------------------------------------
    def start_bot(self) -> bool:
        self._record("start_bot")
        if "start_bot" in self.fail_calls:
            return False
        self.bot_running = True
        return True

    def stop_bot(self) -> bool:
        self._record("stop_bot")
        if "stop_bot" in self.fail_calls:
            return False
        self.bot_running = False
        return True

    def start_trace(self, name: str) -> bool:
        self._record("start_trace", name)
        return "start_trace" not in self.fail_calls

    def stop_trace(self) -> bool:
        self._record("stop_trace")
        return "stop_trace" not in self.fail_calls

    def start_trade(self) -> bool:
        self._record("start_trade")
        return "start_trade" not in self.fail_calls

    def stop_trade(self) -> bool:
        self._record("stop_trade")
        return "stop_trade" not in self.fail_calls

    # -- phBot API: movement and training ----------------------------------
    def move_to(self, x: float, y: float, z: float = 0.0) -> None:
        self._record("move_to", x, y, z)

    def move_to_region(self, region: int, x: float, y: float, z: float = 0.0) -> None:
        self._record("move_to_region", region, x, y, z)

    def generate_path(self, x: float, y: float) -> Any:
        self._record("generate_path", x, y)
        return None

    def generate_script(self, region: int, x: float, y: float, z: float = 0.0) -> Any:
        self._record("generate_script", region, x, y, z)
        return None

    def set_training_position(self, region: int, x: float, y: float, z: float = 0.0) -> bool:
        self._record("set_training_position", region, x, y, z)
        if "set_training_position" in self.fail_calls:
            return False
        if self.training_area is not None:
            self.training_area.update({"region": region, "x": x, "y": y, "z": z})
        return True

    def set_training_script(self, path: str) -> Optional[bool]:
        self._record("set_training_script", path)
        if "set_training_script" in self.fail_calls:
            return None
        if self.training_area is None:
            self.training_area = {"x": 0.0, "y": 0.0, "z": 0.0, "region": 0, "path": "", "radius": 50.0, "pick_radius": 50.0}
        self.training_area["path"] = path
        return True

    def set_training_radius(self, radius: float) -> bool:
        self._record("set_training_radius", radius)
        if "set_training_radius" in self.fail_calls:
            return False
        if self.training_area is not None:
            self.training_area["radius"] = radius
        return True

    def get_training_area(self) -> Any:
        self._record("get_training_area")
        return self.training_area

    def set_training_area(self, name: str) -> bool:
        self._record("set_training_area", name)
        return "set_training_area" not in self.fail_calls

    # -- phBot API: script -------------------------------------------------
    def start_script(self, script: str) -> None:
        self._record("start_script", script)
        self.scripts.append(script)

    def stop_script(self) -> None:
        self._record("stop_script")

    # -- phBot API: packet injection ---------------------------------------
    def inject_joymax(self, opcode: int, data: bytes, encrypted: bool) -> None:
        self._record("inject_joymax", opcode, data, encrypted)
        self.injections.append(Injection("joymax", opcode, bytes(data), encrypted))

    def inject_silkroad(self, opcode: int, data: bytes, encrypted: bool) -> None:
        self._record("inject_silkroad", opcode, data, encrypted)
        self.injections.append(Injection("silkroad", opcode, bytes(data), encrypted))

    # -- phBot API: misc ---------------------------------------------------
    def select_character(self, name: str) -> None:
        self._record("select_character", name)

    def disconnect(self) -> None:
        self._record("disconnect")
        self.in_game = False

    def show_notification(self, title: str, message: str) -> bool:
        self._record("show_notification", title, message)
        self.notifications.append((title, message))
        return isinstance(title, str) and isinstance(message, str)

    def play_wav(self, path: str) -> None:
        self._record("play_wav", path)

    def minimize(self) -> None:
        self._record("minimize")

    def unminimize(self) -> None:
        self._record("unminimize")

    def sort_inventory(self) -> None:
        self._record("sort_inventory")

    def add_alchemy(self, data: Dict[str, Any]) -> None:
        self._record("add_alchemy", data)

    def alchemy_update(self, slot: int, success: bool, plus: int) -> None:
        self._record("alchemy_update", slot, success, plus)

    # -- phBot API: chat ---------------------------------------------------
    def send_chat(self, channel: str, text: str, to: Optional[str] = None) -> bool:
        self._record("phBotChat." + channel.capitalize(), text, to)
        if "chat" in self.fail_calls:
            return False
        self.chats.append(ChatMessage(channel, text, to))
        return True


class FakePhBotChat:
    """The ``phBotChat`` module: every documented call, recorded on the bot."""

    def __init__(self, bot: FakeBot) -> None:
        self._bot = bot

    def All(self, text: str) -> bool:
        return self._bot.send_chat("all", text)

    def Party(self, text: str) -> bool:
        return self._bot.send_chat("party", text)

    def Guild(self, text: str) -> bool:
        return self._bot.send_chat("guild", text)

    def Union(self, text: str) -> bool:
        return self._bot.send_chat("union", text)

    def Stall(self, text: str) -> bool:
        return self._bot.send_chat("stall", text)

    def Global(self, text: str) -> bool:
        return self._bot.send_chat("global", text)

    def Private(self, name: str, text: str) -> bool:
        return self._bot.send_chat("private", text, name)

    def Note(self, name: str, text: str) -> bool:
        return self._bot.send_chat("note", text, name)

    def Notice(self, text: str) -> bool:
        return self._bot.send_chat("notice", text)

    def ClientNotice(self, text: str) -> bool:
        return self._bot.send_chat("client_notice", text)


#: Names the fake ``phBot`` module exports, i.e. what ``from phBot import *``
#: binds. Built from the documented API pages; see docs/api-grounding.md.
PUBLIC_FUNCTIONS = (
    "log",
    "get_character_data", "get_position", "get_party", "get_monsters",
    "get_inventory", "get_pets", "get_guild", "get_academy", "get_quests",
    "get_drops", "get_taxi", "get_client", "get_skills", "get_active_skills",
    "get_mastery", "get_item", "get_item_string", "get_monster",
    "get_monster_string", "get_skill", "get_zone_name", "get_locale",
    "get_encoding", "get_teleport_data", "get_version", "get_config_dir",
    "get_config_path", "get_log_dir", "get_profile", "set_profile",
    "start_bot", "stop_bot", "start_trace", "stop_trace", "start_trade",
    "stop_trade", "move_to", "move_to_region", "generate_path",
    "generate_script", "set_training_position", "set_training_script",
    "set_training_radius", "get_training_area", "set_training_area",
    "start_script", "stop_script", "inject_joymax", "inject_silkroad",
    "select_character", "disconnect", "show_notification", "play_wav",
    "minimize", "unminimize", "sort_inventory", "add_alchemy",
    "alchemy_update",
)


def build_phbot_module(bot: FakeBot, name: str = "phBot") -> types.ModuleType:
    """Build a module object exposing the documented phBot surface."""
    module = types.ModuleType(name)
    module.__doc__ = "Fake phBot module provided by phbot-plugin-kit."
    for func_name in PUBLIC_FUNCTIONS:
        setattr(module, func_name, getattr(bot, func_name))
    module.phBotChat = FakePhBotChat(bot)
    module.__all__ = list(PUBLIC_FUNCTIONS) + ["phBotChat"]
    return module


def build_phbotchat_module(bot: FakeBot, name: str = "phBotChat") -> types.ModuleType:
    """Build a module object standing in for ``import phBotChat``."""
    module = types.ModuleType(name)
    module.__doc__ = "Fake phBotChat module provided by phbot-plugin-kit."
    chat = FakePhBotChat(bot)
    for func_name in ("All", "Party", "Guild", "Union", "Stall", "Global", "Private", "Note", "Notice", "ClientNotice"):
        setattr(module, func_name, getattr(chat, func_name))
    module.__all__ = ["All", "Party", "Guild", "Union", "Stall", "Global", "Private", "Note", "Notice", "ClientNotice"]
    return module
