"""Budget manager: tracks usage against free-tier limits and degrades before any limit is hit."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class Mode(str, Enum):
    NORMAL = "normal"
    CONSERVE = "conserve"      # >=75%: stop optional work (expansion, low-yield refresh)
    CRITICAL = "critical"      # >=90%: only high-value refresh + publication
    HALT = "halt"              # >=100%: preserve data, run nothing optional


@dataclass
class Limit:
    name: str
    cap: float
    unit: str
    used: float = 0.0
    reserve_pct: float = 10.0   # never plan to spend the last N%

    @property
    def pct(self) -> float:
        return 100.0 * self.used / self.cap if self.cap else 100.0

    @property
    def effective_cap(self) -> float:
        return self.cap * (1 - self.reserve_pct / 100)


@dataclass
class BudgetManager:
    limits: dict[str, Limit] = field(default_factory=dict)

    def add(self, name: str, cap: float, unit: str, used: float = 0.0, reserve_pct: float = 10.0) -> None:
        self.limits[name] = Limit(name, cap, unit, used, reserve_pct)

    def record(self, name: str, amount: float) -> None:
        self.limits[name].used += amount

    def mode(self) -> Mode:
        worst = max((l.pct for l in self.limits.values()), default=0.0)
        return Mode.HALT if worst >= 100 else Mode.CRITICAL if worst >= 90 else Mode.CONSERVE if worst >= 75 else Mode.NORMAL

    def allows(self, task_kind: str, est: dict[str, float] | None = None) -> bool:
        """task_kind: core | refresh | expansion | maintenance. Estimates must fit under effective cap."""
        m = self.mode()
        if m == Mode.HALT:
            return False
        if m == Mode.CRITICAL and task_kind not in ("core",):
            return False
        if m == Mode.CONSERVE and task_kind in ("expansion", "maintenance"):
            return False
        for k, v in (est or {}).items():
            l = self.limits[k]
            if l.used + v > l.effective_cap and task_kind != "core":
                return False
            if l.used + v > l.cap:
                return False
        return True

    def report(self) -> list[dict]:
        return [{"name": l.name, "used": l.used, "cap": l.cap, "unit": l.unit, "pct": round(l.pct, 1)} for l in self.limits.values()]
