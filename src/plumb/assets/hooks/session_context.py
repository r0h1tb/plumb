#!/usr/bin/env python3
"""SessionStart — tell a new or compacted session what run it walked into.

Compaction and `/clear` both drop the thread's memory of an in-flight run. The
artefact on disk survives, so the cheapest possible recovery is to point at it:
one short line naming the file, its status, and its open criteria.

This deliberately does **not** paste the artefact in. A summary someone else wrote
is worse than the file itself, and the agent can read the file when it needs to.
"""

from __future__ import annotations

import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _lib.io import Event, Response, context, run

ARTEFACT_DIRS = ("docs/builds", "docs/plans")
OPEN_STATUSES = ("IN PROGRESS", "PENDING APPROVAL", "APPROVED")
STALE_AFTER_SECONDS = 24 * 3600

_UNCHECKED = re.compile(r"^\s*-\s*\[ \]\s*(.+)$", re.MULTILINE)
_STATUS = re.compile(r"\*\*Status:\*\*\s*(.+)")


def newest_open_artefact(cwd: Path) -> tuple[Path, str, str] | None:
    """The most recently touched artefact still in an open state."""
    best: tuple[float, Path, str, str] | None = None
    now = time.time()

    for rel in ARTEFACT_DIRS:
        directory = cwd / rel
        if not directory.is_dir():
            continue
        for path in directory.glob("*.md"):
            try:
                mtime = path.stat().st_mtime
                if now - mtime > STALE_AFTER_SECONDS:
                    continue
                text = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue

            match = _STATUS.search(text)
            if not match:
                continue
            status = match.group(1).strip()
            if not any(status.startswith(s) for s in OPEN_STATUSES):
                continue

            if best is None or mtime > best[0]:
                best = (mtime, path, status, text)

    if best is None:
        return None
    return best[1], best[2], best[3]


def handler(event: Event) -> Response | None:
    cwd = Path(event.get("cwd") or Path.cwd())
    found = newest_open_artefact(cwd)
    if found is None:
        return None

    path, status, text = found
    rel = path.relative_to(cwd) if path.is_relative_to(cwd) else path

    open_items = [m.strip() for m in _UNCHECKED.findall(text)][:6]
    lines = [f"A run is in progress: `{rel}` — **{status}**."]

    if open_items:
        lines.append("")
        lines.append("Still open:")
        lines.extend(f"- {item}" for item in open_items)

    lines += [
        "",
        "Read the file before continuing — it holds the contract, the evidence "
        "ledger and the round log. Do not restart the run from scratch.",
    ]

    return context("SessionStart", "\n".join(lines))


if __name__ == "__main__":
    run(handler)
