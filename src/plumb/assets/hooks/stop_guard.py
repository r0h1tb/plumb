#!/usr/bin/env python3
"""Stop — hold the session open while a run is mid-contract.

``/land`` and ``/plan`` both write a status line into their artefact. If a run is
still `IN PROGRESS` when the model decides it is finished, this hook says so once
and lets the turn continue.

Three properties keep this from becoming a trap:

* **It fires once per artefact.** A guard that blocks repeatedly is a hostage
  situation, not a safety net.
* **Only for artefacts touched in the last few hours.** A plan abandoned last
  week must never hold today's unrelated session open.
* **The escape hatch is documented in the message itself.** Stopping twice in
  quick succession always works, and the user is told so at the moment they need
  to know it.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _lib.io import block, run  # noqa: E402
from _lib.state import recent, seen  # noqa: E402

ARTEFACT_DIRS = ("docs/builds", "docs/plans")
OPEN_STATUSES = ("IN PROGRESS", "PENDING APPROVAL", "APPROVED")

# Older than this and the artefact is history, not an active run.
STALE_AFTER_SECONDS = 6 * 3600
# Two stops inside this window always ends the session, whatever the artefact says.
DOUBLE_STOP_SECONDS = 60


def open_artefacts(cwd: Path) -> list[tuple[Path, str]]:
    """Recently-modified artefacts whose status line is still open."""
    found: list[tuple[Path, str]] = []
    now = time.time()

    for rel in ARTEFACT_DIRS:
        directory = cwd / rel
        if not directory.is_dir():
            continue
        for path in directory.glob("*.md"):
            try:
                if now - path.stat().st_mtime > STALE_AFTER_SECONDS:
                    continue
                head = path.read_text(encoding="utf-8", errors="replace")[:2000]
            except OSError:
                continue
            for status in OPEN_STATUSES:
                if f"**Status:** {status}" in head:
                    found.append((path, status))
                    break

    return found


def handler(event: dict) -> dict | None:
    session = str(event.get("session_id", ""))
    cwd = Path(event.get("cwd") or Path.cwd())

    # Escape hatch first: a second stop shortly after the first always wins.
    if recent("stop", session, window=DOUBLE_STOP_SECONDS):
        return None

    artefacts = open_artefacts(cwd)
    if not artefacts:
        return None

    path, status = artefacts[0]

    # One hold per artefact per session. After that the user is in charge.
    if seen("held", session, str(path)):
        return None

    rel = path.relative_to(cwd) if path.is_relative_to(cwd) else path

    if status == "PENDING APPROVAL":
        reason = (
            f"`{rel}` is still PENDING APPROVAL. Present the plan and wait for an "
            "answer — the approval gate is the reason /plan exists."
        )
    else:
        reason = (
            f"`{rel}` is still {status}. Either finish the run and set the status "
            "(VERIFIED / COMPLETE / UNRESOLVED), or say plainly what is blocking it. "
            "An unresolved criterion reported honestly is a fine outcome; a run that "
            "quietly stops is not."
        )

    return block(reason + "\n\n(Stopping again within a minute ends the session regardless.)")


if __name__ == "__main__":
    run(handler)
