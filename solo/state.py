"""State machine for .solo/state.json — checkpoint/resume/skip for the Solo lifecycle.

Each .solo/state.json tracks one level of the project hierarchy:
  - Parent  (.solo/state.json):                         decompose, integrate, review, ship
  - Module  (modules/<name>/.solo/state.json):          spec, develop, archive
  - Integration (integration/.solo/state.json):         integrate

State transitions are deterministic.  Writing an invalid transition raises
``ValidationError``.  Phases are stored in insertion order so consumers
can render them as a timeline.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal, Optional


# ---------------------------------------------------------------------------
# Schema
# ---------------------------------------------------------------------------

PhaseName = Literal[
    "init",
    "research",
    "architect",
    "decompose",
    "develop",
    "integrate",
    "review",
    "ship",
    "maintain",
]

PhaseStatus = Literal[
    "pending",
    "in_progress",
    "blocked",
    "done",
    "approved",
    "failed",
    "skipped",
]

VALID_PHASES: tuple[PhaseName, ...] = (
    "init", "research", "architect", "decompose",
    "develop", "integrate", "review", "ship", "maintain",
)

# Allowed transitions per phase.  A phase can be *any* PhaseStatus at first
# write; subsequent writes follow these rules.
_TRANSITIONS: dict[PhaseStatus, tuple[PhaseStatus, ...]] = {
    "pending":       ("in_progress", "skipped"),
    "in_progress":   ("done", "failed", "blocked", "pending"),
    "blocked":       ("in_progress", "done", "failed"),
    "done":          ("approved",),
    "approved":      (),
    "failed":        ("in_progress",),
    "skipped":       (),
}

_PHASE_RE = re.compile(r"^[a-z][a-z_]*$")


# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------


@dataclass
class ModuleState:
    """Per-module development state inside the \*.solo/state.json."""
    status: PhaseStatus = "pending"
    total_changes: int = 0
    shipped_changes: int = 0
    active_change: Optional[str] = None
    active_phase: Optional[str] = None
    blocked_on: list[str] = field(default_factory=list)
    completed_at: Optional[str] = None


@dataclass
class PhaseRecord:
    """A single phase or sub-phase in the timeline."""
    name: str
    status: PhaseStatus = "pending"
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    note: Optional[str] = None


@dataclass
class SoloState:
    """Full .solo/state.json content."""
    version: int = 1
    project: str = ""
    phase: PhaseName = "init"
    subphase: str = ""

    # Timeline of all completed/in-progress phases in order.
    timeline: list[PhaseRecord] = field(default_factory=list)

    # Per-phase detail (reserved for future structured data).
    # phase_data: dict[str, Any] = field(default_factory=dict)

    # Per-module states (only meaningful at parent level).
    modules: dict[str, ModuleState] = field(default_factory=dict)

    # User gate approvals.
    gates: dict[str, str] = field(default_factory=dict)

    # Token budget tracking.
    budget_total: Optional[int] = None
    budget_used: int = 0

    # Current git HEAD (set after checkpoints).
    git_head: Optional[str] = None

    # Human-readable notes.
    notes: Optional[str] = None

    @classmethod
    def from_file(cls, path: Path) -> "SoloState":
        """Load from a JSON file, with validation."""
        if not path.is_file():
            return cls()
        raw = json.loads(path.read_text())
        return cls._from_dict(raw)

    @classmethod
    def _from_dict(cls, raw: dict) -> "SoloState":
        obj = cls(
            version=raw.get("version", 1),
            project=raw.get("project", ""),
            phase=raw.get("phase", "init"),
            subphase=raw.get("subphase", ""),
            timeline=[PhaseRecord(**p) for p in raw.get("timeline", [])],
            modules={k: ModuleState(**v) for k, v in raw.get("modules", {}).items()},
            gates=raw.get("gates", {}),
            budget_total=raw.get("budget_total"),
            budget_used=raw.get("budget_used", 0),
            git_head=raw.get("git_head"),
            notes=raw.get("notes"),
        )
        obj._validate()
        return obj

    def to_dict(self) -> dict:
        d = asdict(self)
        d["timeline"] = [asdict(r) for r in self.timeline]
        d["modules"] = {k: asdict(v) for k, v in self.modules.items()}
        return d

    def write(self, path: Path) -> None:
        """Serialise and write to *path* (atomically via rename)."""
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.to_dict(), indent=2, default=str))
        tmp.rename(path)

    # ------------------------------------------------------------------
    # Transitions
    # ------------------------------------------------------------------

    def set_phase(self, name: PhaseName, status: PhaseStatus, note: Optional[str] = None) -> None:
        """Transition the current phase to *status*.

        This does NOT update the ``.phase`` field — that is the *active*
        phase and is managed separately via ``enter_phase()``.
        """
        name_s = str(name)
        if not _PHASE_RE.match(name_s):
            raise ValidationError(f"Invalid phase name: {name_s!r}")

        existing = next((r for r in self.timeline if r.name == name_s), None)
        if existing:
            allowed = _TRANSITIONS.get(existing.status, ())
            if status not in allowed and existing.status != status:
                raise ValidationError(
                    f"Cannot transition phase {name_s!r} from {existing.status!r} "
                    f"to {status!r}.  Allowed: {allowed}"
                )
            existing.status = status
            if status == "in_progress":
                existing.started_at = existing.started_at or _now()
            if status in ("done", "approved", "failed", "skipped"):
                existing.completed_at = _now()
            if note:
                existing.note = note
        else:
            rec = PhaseRecord(
                name=name_s,
                status=status,
                started_at=_now() if status == "in_progress" else None,
                completed_at=_now() if status in ("done", "approved", "failed", "skipped") else None,
                note=note,
            )
            self.timeline.append(rec)

    def enter_phase(self, name: PhaseName) -> None:
        """Set the active phase and mark it in_progress."""
        self.phase = name
        self.set_phase(name, "in_progress")

    def complete_phase(self, name: PhaseName, status: PhaseStatus = "done", note: Optional[str] = None) -> None:
        """Mark a phase as *status* (default ``done``) and record completion time."""
        self.set_phase(name, status, note=note)

    @property
    def next_phase(self) -> Optional[PhaseName]:
        """Return the next unstarted phase in declaration order, or ``None``."""
        started = {r.name for r in self.timeline if r.status != "pending"}
        for p in VALID_PHASES:
            if p not in started:
                return p
        return None

    def gate_approve(self, gate: str) -> None:
        """Record a user gate approval."""
        self.gates[gate] = "approved"

    @property
    def is_complete(self) -> bool:
        """All phases done or skipped?"""
        return all(
            r.status in ("done", "approved", "skipped")
            for r in self.timeline
        )

    # ------------------------------------------------------------------
    # Module helpers (parent level only)
    # ------------------------------------------------------------------

    def upsert_module(self, name: str, **overrides) -> ModuleState:
        """Create or update a module entry."""
        existing = self.modules.get(name, ModuleState())
        for k, v in overrides.items():
            if hasattr(existing, k):
                setattr(existing, k, v)
        self.modules[name] = existing
        return existing

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _validate(self) -> None:
        if self.version != 1:
            raise ValidationError(f"Unsupported state version: {self.version}")
        if self.phase not in VALID_PHASES:
            raise ValidationError(f"Invalid phase: {self.phase!r}")
        # Validate timeline entries
        for r in self.timeline:
            if r.status not in _TRANSITIONS:
                raise ValidationError(f"Invalid status in timeline: {r.status!r}")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class ValidationError(ValueError):
    """Raised on invalid state transitions or malformed state files."""
