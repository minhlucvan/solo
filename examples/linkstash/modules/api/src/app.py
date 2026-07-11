"""api::cli — a small command-line frontend that consumes core::store.

During isolated development this module would talk to a generated *stub* of
core (see `solo-stub`). At integration the stub is replaced by the real
`core.store` implementation — which is what the path wiring below does.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

# Integration wiring: make the real `core::store` provider importable.
# In isolation this line would instead point at a generated stub.
_CORE_SRC = Path(__file__).resolve().parents[2] / "core" / "src"
if str(_CORE_SRC) not in sys.path:
    sys.path.insert(0, str(_CORE_SRC))

import store  # noqa: E402  (provided by the core module)


def add(url: str, title: str) -> str:
    """Save a bookmark and return a human-readable confirmation line."""
    rec = store.save(url, title)
    return f"saved [{rec.id}] {rec.title} -> {rec.url}"


def find(text: str) -> list[str]:
    """Return formatted lines for every bookmark matching *text*."""
    return [f"[{r.id}] {r.title} -> {r.url}" for r in store.search(text)]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="linkstash", description="A tiny bookmark manager.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_add = sub.add_parser("add", help="add a bookmark")
    p_add.add_argument("url")
    p_add.add_argument("title")

    p_find = sub.add_parser("find", help="search bookmarks")
    p_find.add_argument("text")

    sub.add_parser("ping", help="health check")
    return parser


def main(argv: list[str] | None = None) -> int:
    # Persist across CLI invocations by default (tests set this to "" for
    # in-memory isolation, or point it at a temp file).
    os.environ.setdefault("LINKSTASH_DB", str(Path.cwd() / ".linkstash.json"))
    args = build_parser().parse_args(argv)
    if args.cmd == "add":
        print(add(args.url, args.title))
    elif args.cmd == "find":
        hits = find(args.text)
        print("\n".join(hits) if hits else "(no matches)")
    elif args.cmd == "ping":
        print("ok" if store.ping() else "down")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
