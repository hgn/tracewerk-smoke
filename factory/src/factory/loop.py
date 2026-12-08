"""Deterministische Schleifensteuerung: Abhängigkeitswahl, 3-Strikes-Halt, Budget-Guard."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field


@dataclass(frozen=True)
class TicketNode:
    id: str
    status: str  # open | in-progress | in-review | done | blocked
    depends_on: tuple[str, ...] = ()
    req_ids: tuple[str, ...] = ()


def select_next_ticket(tickets: list[TicketNode]) -> TicketNode | None:
    """Wählt deterministisch das nächste offene Ticket ohne unerledigte Abhängigkeiten."""
    done_ids = {t.id for t in tickets if t.status == "done"}
    ready = [
        t
        for t in tickets
        if t.status == "open" and all(dep in done_ids for dep in t.depends_on)
    ]
    if not ready:
        return None
    return sorted(ready, key=lambda t: t.id)[0]


@dataclass
class StrikeTracker:
    """Zählt identische Befunde je Ticket und löst bei Erreichen des Limits HALT aus."""

    max_strikes: int = 3
    _counts: dict[tuple[str, str], int] = field(default_factory=dict)

    @staticmethod
    def fingerprint(finding_summary: str) -> str:
        normalized = " ".join(finding_summary.lower().split())
        return hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:12]

    def record(self, ticket_id: str, finding_summary: str) -> tuple[int, bool]:
        """Liefert (aktuelle_strikes, should_halt)."""
        key = (ticket_id, self.fingerprint(finding_summary))
        count = self._counts.get(key, 0) + 1
        self._counts[key] = count
        return count, count >= self.max_strikes
