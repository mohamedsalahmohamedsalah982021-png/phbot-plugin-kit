"""phbot-plugin-kit: run and test phBot plugins outside the game.

The package gives a plugin the two modules phBot provides (``phBot`` and
``QtBind``) as fakes, loads the plugin the way phBot does, and lets a test call
each hook by hand. See README.md for the API tour and docs/api-grounding.md for
which parts come from the published plugin documentation.
"""

from .errors import HookContractError, PhBotKitError, PluginLoadError, QtBindContractError
from .fakebot import (
    CHAT_ALL,
    CHAT_GLOBAL,
    CHAT_GUILD,
    CHAT_NOTE,
    CHAT_PARTY,
    CHAT_PRIVATE,
    CHAT_STALL,
    CHAT_TYPES,
    CHAT_UNION,
    DEFAULT_CHARACTER,
    ChatMessage,
    FakeBot,
    Injection,
)
from .fakeqt import FakeQtBind, Gui, Widget
from .harness import ContractViolation, HookResult, PluginHarness
from .hooks import HOOKS, PACKET_HOOKS
from .loader import PluginModule, load_plugin, load_source
from .simulate import HookSimulator

__version__ = "0.1.0"

_LINT_EXPORTS = ("Finding", "lint_path", "lint_paths", "lint_source", "lint_main")


def __getattr__(name: str):
    """Import the linter on first use.

    Keeping it out of the package import means ``python -m phbot_kit.lint``
    does not warn about a module that is already in ``sys.modules``.
    """
    if name in _LINT_EXPORTS:
        from . import lint as _lint

        value = _lint.main if name == "lint_main" else getattr(_lint, name)
        globals()[name] = value
        return value
    raise AttributeError("module %r has no attribute %r" % (__name__, name))

__all__ = [
    "CHAT_ALL", "CHAT_GLOBAL", "CHAT_GUILD", "CHAT_NOTE", "CHAT_PARTY",
    "CHAT_PRIVATE", "CHAT_STALL", "CHAT_TYPES", "CHAT_UNION",
    "ContractViolation", "ChatMessage", "DEFAULT_CHARACTER", "FakeBot",
    "FakeQtBind", "Finding", "Gui", "HOOKS", "HookContractError",
    "HookResult", "HookSimulator", "Injection", "PACKET_HOOKS",
    "PhBotKitError", "PluginHarness", "PluginLoadError", "PluginModule",
    "QtBindContractError", "Widget", "__version__", "lint_main", "lint_path",
    "lint_paths", "lint_source", "load_plugin", "load_source",
]
