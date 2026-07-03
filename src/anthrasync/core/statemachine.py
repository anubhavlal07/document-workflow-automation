"""Declarative status state machine shared by all workflows.

Each workflow declares an initial status and a set of ``(status, action) ->
status`` transitions. The generic review handler uses this to enforce legal
moves and to record ``from_status``/``to_status`` in the audit log.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from anthrasync.core.errors import TransitionError


@dataclass(frozen=True)
class StatusMachine:
    initial: str
    transitions: dict[tuple[str, str], str]
    terminal: frozenset[str] = field(default_factory=frozenset)

    @property
    def statuses(self) -> set[str]:
        out = {self.initial, *self.terminal}
        for (src, _), dst in self.transitions.items():
            out.add(src)
            out.add(dst)
        return out

    def actions_from(self, status: str) -> list[str]:
        return [action for (src, action) in self.transitions if src == status]

    def can(self, status: str, action: str) -> bool:
        return (status, action) in self.transitions

    def apply(self, status: str, action: str) -> str:
        try:
            return self.transitions[(status, action)]
        except KeyError as exc:
            raise TransitionError(
                f"Illegal transition: action '{action}' not allowed from '{status}' "
                f"(allowed: {self.actions_from(status) or 'none'})"
            ) from exc

    def is_terminal(self, status: str) -> bool:
        return status in self.terminal
