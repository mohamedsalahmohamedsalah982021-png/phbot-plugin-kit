"""A hook simulator: play a timeline of bot events at a plugin.

The four hooks where plugin bugs hide are packet handling, chat handling, the
``event_loop`` tick and ``joined_game``. Each has a method here; ``play`` runs
a list of steps in order and returns every hook result, so a test reads like a
session::

    sim = HookSimulator(harness)
    sim.joined_game()
    sim.tick(3)
    sim.chat("ping", CHAT_PARTY, "Tester")
    sim.packet_joymax(0x1234, b"\\x00\\x01")

Nothing here knows a packet layout, an opcode table or the game. Payloads are
bytes you choose; the simulator only hands them to the plugin and records what
came back.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Sequence, Union

from .fakebot import CHAT_PARTY
from .harness import HookResult, PluginHarness

Step = Union[str, Callable[[], Any], tuple]


@dataclass
class HookSimulator:
    """Plays hooks against one harness and keeps the timeline."""

    harness: PluginHarness
    timeline: List[HookResult] = field(default_factory=list)
    steps_played: int = 0

    # -- primitives --------------------------------------------------------
    def _keep(self, result: HookResult) -> HookResult:
        self.timeline.append(result)
        return result

    def _keep_many(self, results: Sequence[HookResult]) -> List[HookResult]:
        self.timeline.extend(results)
        return list(results)

    def joined_game(self, character: Optional[Dict[str, Any]] = None) -> HookResult:
        """Character selected. Character data is still empty when this fires."""
        return self._keep(self.harness.joined_game(character))

    def tick(self, times: int = 1) -> List[HookResult]:
        """``event_loop``, once per 500 ms."""
        return self._keep_many(self.harness.tick(times))

    def chat(self, msg: str, chat_type: int = CHAT_PARTY, player: Optional[str] = None) -> HookResult:
        return self._keep(self.harness.chat(msg, chat_type, player))

    def packet_joymax(self, opcode: int, data: bytes = b"") -> HookResult:
        """A packet from the server; ``forwarded`` is the hook's return value."""
        return self._keep(self.harness.packet_joymax(opcode, data))

    def packet_silkroad(self, opcode: int, data: bytes = b"") -> HookResult:
        """A packet from the client; ``forwarded`` is the hook's return value."""
        return self._keep(self.harness.packet_silkroad(opcode, data))

    def event(self, event_type: int, data: Any = "") -> HookResult:
        return self._keep(self.harness.event(event_type, data))

    def connected(self) -> HookResult:
        return self._keep(self.harness.connected())

    def disconnected(self) -> HookResult:
        return self._keep(self.harness.disconnected())

    def teleported(self) -> HookResult:
        return self._keep(self.harness.teleported())

    def finished(self) -> HookResult:
        return self._keep(self.harness.finished())

    # -- scripted play -----------------------------------------------------
    def play(self, steps: Sequence[Step]) -> List[HookResult]:
        """Run steps in order.

        A step is ``(method_name, *args)``, a plain callable, or a string that
        names a zero-argument step such as ``"joined_game"`` or ``"tick"``.
        """
        out: List[HookResult] = []
        for step in steps:
            self.steps_played += 1
            if callable(step):
                value = step()
            elif isinstance(step, str):
                value = getattr(self, step)()
            elif isinstance(step, tuple) and step:
                name, args = step[0], step[1:]
                value = getattr(self, name)(*args)
            else:
                raise TypeError("cannot play step %r" % (step,))
            if isinstance(value, HookResult):
                out.append(value)
            elif isinstance(value, list):
                out.extend(value)
        return out

    # -- reading the result ------------------------------------------------
    def dropped_packets(self) -> List[HookResult]:
        """Packet results the plugin asked phBot to drop (returned False)."""
        return [r for r in self.timeline if r.hook in ("handle_joymax", "handle_silkroad") and r.forwarded is False]

    def summary(self) -> str:
        """A one-line-per-event trace, handy when a test fails."""
        lines = []
        for r in self.timeline:
            extra = "" if r.forwarded is None else " forwarded=%s" % r.forwarded
            lines.append("%s%s returned=%r" % (r.hook, extra, r.returned))
        return "\n".join(lines)
