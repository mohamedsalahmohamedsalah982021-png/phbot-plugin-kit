"""The harness: a fake phBot, a fake QtBind, and hooks you can call by hand."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from .errors import HookContractError
from .fakebot import (
    CHAT_PARTY,
    FakeBot,
    build_phbot_module,
    build_phbotchat_module,
)
from .fakeqt import FakeQtBind, build_qtbind_module
from .hooks import PACKET_HOOKS
from .loader import InstalledFakes, PluginModule, load_source, module_name_for, read_plugin_source


@dataclass(frozen=True)
class HookResult:
    """What happened when one hook was called."""

    hook: str
    returned: Any
    present: bool
    forwarded: Optional[bool] = None
    plugin: Optional[str] = None


@dataclass(frozen=True)
class ContractViolation:
    """A packet hook returned something other than True or False."""

    hook: str
    returned: Any
    plugin: str

    def __str__(self) -> str:  # pragma: no cover - message only
        return "%s in %s returned %r; the docs describe True/False only" % (
            self.hook,
            self.plugin,
            self.returned,
        )


@dataclass
class PluginHarness:
    """Load plugins and drive their hooks without phBot or the game.

    Use it as a context manager so the fake modules are installed only while
    the harness is open::

        with PluginHarness() as harness:
            plugin = harness.load("my_plugin.py")
            harness.joined_game({"name": "Tester"})
            harness.chat("ping", CHAT_PARTY, "Tester")
            assert harness.chats[0].text == "pong"
    """

    bot: FakeBot = field(default_factory=FakeBot)
    qt: FakeQtBind = field(default_factory=FakeQtBind)
    strict: bool = True
    plugins: List[PluginModule] = field(default_factory=list)
    contract_violations: List[ContractViolation] = field(default_factory=list)
    results: List[HookResult] = field(default_factory=list)
    script_results: List[Any] = field(default_factory=list)
    _fakes: Optional[InstalledFakes] = None

    # -- lifecycle ---------------------------------------------------------
    def __enter__(self) -> "PluginHarness":
        self.install()
        return self

    def __exit__(self, *exc_info: Any) -> None:
        self.uninstall()
        return None

    def install(self) -> "PluginHarness":
        """Put the fake phBot, phBotChat and QtBind modules in sys.modules."""
        if self._fakes is not None:
            return self
        self.qt.strict = self.strict
        self._fakes = InstalledFakes(
            {
                "phBot": build_phbot_module(self.bot),
                "phBotChat": build_phbotchat_module(self.bot),
                "QtBind": build_qtbind_module(self.qt),
            }
        )
        self._fakes.__enter__()
        return self

    def uninstall(self) -> None:
        if self._fakes is not None:
            self._fakes.__exit__(None, None, None)
            self._fakes = None

    # -- loading -----------------------------------------------------------
    def load(self, path: Any, name: Optional[str] = None) -> PluginModule:
        """Load a plugin file against this harness's fakes."""
        self.install()
        path = Path(path)
        source = read_plugin_source(path)
        return self.load_source(source, filename=str(path), name=name)

    def load_source(self, source: str, filename: str = "<plugin>", name: Optional[str] = None) -> PluginModule:
        """Load plugin source against this harness's fakes."""
        self.install()
        module_name = name or module_name_for(filename)
        # QtBind.init must receive the module's own __name__; check it while
        # the module body runs, then stop expecting it.
        self.qt.expected_module_name = module_name
        try:
            plugin = load_source(source, filename=filename, name=module_name)
        finally:
            self.qt.expected_module_name = None
        self.plugins.append(plugin)
        return plugin

    @property
    def plugin(self) -> PluginModule:
        """The first loaded plugin; most tests load exactly one."""
        if not self.plugins:
            raise HookContractError("no plugin is loaded on this harness")
        return self.plugins[0]

    # -- calling hooks -----------------------------------------------------
    def call_hook(self, hook: str, *args: Any) -> HookResult:
        """Call one hook on every loaded plugin that defines it."""
        returned: Any = None
        present = False
        plugin_name = ""
        for plugin in self.plugins:
            if not plugin.has(hook):
                continue
            present = True
            plugin_name = plugin.name
            returned = plugin.call(hook, *args)
        forwarded = None
        if present and hook in PACKET_HOOKS:
            if isinstance(returned, bool):
                forwarded = returned
            else:
                violation = ContractViolation(hook, returned, plugin_name)
                self.contract_violations.append(violation)
                if self.strict:
                    raise HookContractError(str(violation))
        result = HookResult(hook, returned, present, forwarded, plugin_name or None)
        self.results.append(result)
        return result

    def call_all(self, hook: str, *args: Any) -> List[HookResult]:
        """Call a hook on each plugin separately, returning one result each."""
        out = []
        for plugin in list(self.plugins):
            if not plugin.has(hook):
                continue
            out.append(self.call_hook_on(plugin, hook, *args))
        return out

    def call_hook_on(self, plugin: PluginModule, hook: str, *args: Any) -> HookResult:
        returned = plugin.call(hook, *args)
        forwarded = None
        if hook in PACKET_HOOKS:
            if isinstance(returned, bool):
                forwarded = returned
            else:
                violation = ContractViolation(hook, returned, plugin.name)
                self.contract_violations.append(violation)
                if self.strict:
                    raise HookContractError(str(violation))
        result = HookResult(hook, returned, True, forwarded, plugin.name)
        self.results.append(result)
        return result

    # -- the hooks, by name ------------------------------------------------
    def connected(self) -> HookResult:
        return self.call_hook("connected")

    def disconnected(self) -> HookResult:
        return self.call_hook("disconnected")

    def joined_game(self, character: Optional[Dict[str, Any]] = None) -> HookResult:
        """Fire ``joined_game``.

        The docs say no character data is loaded when it runs, so the fake
        leaves ``get_character_data()`` empty unless you pass overrides; those
        are loaded after the hook returns, as the real bot does a moment later.
        """
        self.bot.enter_world()
        result = self.call_hook("joined_game")
        if character is not None:
            self.bot.load_character(**character)
        return result

    def teleported(self) -> HookResult:
        return self.call_hook("teleported")

    def finished(self) -> HookResult:
        return self.call_hook("finished")

    def character_listing(self, names: List[str]) -> HookResult:
        return self.call_hook("character_listing", names)

    def tick(self, times: int = 1) -> List[HookResult]:
        """Fire ``event_loop`` ``times`` times, as phBot does every 500 ms."""
        return [self.call_hook("event_loop") for _ in range(times)]

    def chat(self, msg: str, chat_type: int = CHAT_PARTY, player: Optional[str] = None) -> HookResult:
        return self.call_hook("handle_chat", chat_type, player, msg)

    def event(self, event_type: int, data: Any = "") -> HookResult:
        return self.call_hook("handle_event", event_type, str(data))

    def packet_joymax(self, opcode: int, data: bytes = b"") -> HookResult:
        return self.call_hook("handle_joymax", opcode, bytearray(data))

    def packet_silkroad(self, opcode: int, data: bytes = b"") -> HookResult:
        return self.call_hook("handle_silkroad", opcode, bytearray(data))

    def script_command(self, name: str, args: List[str]) -> Any:
        """Call a walk-script command function, the way phBot does.

        phBot passes the whole line as a list of strings, ``args[0]`` being the
        command name, and uses the returned integer as milliseconds to sleep.
        """
        if not self.plugins:
            raise HookContractError("no plugin is loaded on this harness")
        func = getattr(self.plugin.module, name, None)
        if func is None or not callable(func):
            raise HookContractError("plugin has no script command %r" % name)
        result = func(list(args))
        self.script_results.append(result)
        return result

    # -- assertions --------------------------------------------------------
    @property
    def log_text(self) -> str:
        return "\n".join(self.bot.log_lines)

    @property
    def chats(self) -> list:
        return self.bot.chats

    @property
    def injections(self) -> list:
        return self.bot.injections

    def assert_logged(self, fragment: str) -> None:
        if fragment not in self.log_text:
            raise AssertionError("no log line contains %r; log was:\n%s" % (fragment, self.log_text))

    def assert_chat(self, text: str, channel: Optional[str] = None) -> None:
        for message in self.bot.chats:
            if message.text == text and (channel is None or message.channel == channel):
                return
        raise AssertionError(
            "no %s chat %r; sent: %r" % (channel or "any", text, [str(c) for c in self.bot.chats])
        )

    def assert_no_contract_violations(self) -> None:
        if self.contract_violations:
            raise AssertionError(
                "packet hook contract violations: %s"
                % "; ".join(str(v) for v in self.contract_violations)
            )
