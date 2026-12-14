"""The hooks phBot calls in a plugin, from the documented Events page.

https://plugins.phbot.org/phbot-api/events
"""

from __future__ import annotations

from typing import Dict, Tuple

#: hook name -> (number of positional parameters, kind)
HOOKS: Dict[str, Tuple[int, str]] = {
    "finished": (0, "lifecycle"),
    "connected": (0, "lifecycle"),
    "disconnected": (0, "lifecycle"),
    "joined_game": (0, "lifecycle"),
    "teleported": (0, "lifecycle"),
    "event_loop": (0, "tick"),
    "handle_joymax": (2, "packet"),
    "handle_silkroad": (2, "packet"),
    "handle_chat": (3, "chat"),
    "handle_event": (2, "event"),
    "character_listing": (1, "lifecycle"),
}

PACKET_HOOKS = ("handle_joymax", "handle_silkroad")

#: Hooks whose return value phBot's docs do not describe; the kit ignores them.
IGNORED_RETURN_HOOKS = tuple(
    name for name, (_, kind) in HOOKS.items() if name not in PACKET_HOOKS
)
