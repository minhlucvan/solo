"""core::store — in-memory bookmark storage with substring search.

Implements the `core::store` interface contract
(see docs/interfaces/core--api.md). Public functions save/search/get/ping
are the exports audited by `solo-audit`.
"""

from __future__ import annotations

import json
import os
import uuid
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path


@dataclass
class Record:
    """A single stored bookmark."""

    url: str
    title: str
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    created_at: str = field(
        default_factory=lambda: datetime.now(UTC).isoformat(timespec="seconds")
    )

    def to_dict(self) -> dict:
        return asdict(self)


# A process-local store. When the ``LINKSTASH_DB`` env var points at a file the
# store also persists there, so the CLI keeps data across invocations. With the
# var unset the store is pure in-memory — which is what the unit tests use.
_DB: dict[str, Record] = {}


def _db_path() -> Path | None:
    raw = os.environ.get("LINKSTASH_DB")
    return Path(raw) if raw else None


def _load() -> None:
    path = _db_path()
    if path and path.is_file():
        _DB.clear()
        for row in json.loads(path.read_text()):
            _DB[row["id"]] = Record(**row)


def _persist() -> None:
    path = _db_path()
    if path:
        path.write_text(json.dumps([r.to_dict() for r in _DB.values()], indent=2))


def save(url: str, title: str) -> Record:
    """Persist a new bookmark and return the created Record."""
    _load()
    rec = Record(url=url, title=title)
    _DB[rec.id] = rec
    _persist()
    return rec


def search(text: str) -> list[Record]:
    """Return bookmarks whose title or url contains *text* (case-insensitive)."""
    _load()
    needle = text.lower()
    return [r for r in _DB.values() if needle in r.title.lower() or needle in r.url.lower()]


def get(id: str) -> Record:
    """Fetch a single bookmark by id. Raises KeyError if absent."""
    _load()
    return _DB[id]


def ping() -> bool:
    """Health check — the store is always ready."""
    return True


def reset() -> None:
    """Test helper: clear the in-memory store and any backing file."""
    _DB.clear()
    _persist()
