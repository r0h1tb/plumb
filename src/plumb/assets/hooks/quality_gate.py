#!/usr/bin/env python3
"""PostToolUse(Write|Edit) — lint the file that was just written.

**This hook never blocks an edit.** It reports findings as context and lets the
agent decide. That is a deliberate stance, not a limitation:

* A blocking gate on a *generated* file, a scratch file, or a deliberate
  work-in-progress turns a helpful check into an obstacle to route around — and
  agents are good at routing around obstacles.
* A gate that fires on the wrong thing teaches everyone to ignore gate output.
* The agent almost always fixes a lint finding it is told about. Blocking buys
  very little and costs the trust that makes the next finding get read.

Findings are the linter's own words. Plumb does not editorialise; the tool the
project configured already said it better.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _checkers.registry import check  # noqa: E402
from _lib.io import context, run, tool_path  # noqa: E402

# Paths where a lint finding is noise: not authored by hand, or not ours.
SKIP_PARTS = {
    "node_modules",
    ".venv",
    "venv",
    "dist",
    "build",
    "target",
    "__pycache__",
    ".git",
    "vendor",
    ".next",
    "coverage",
    ".mypy_cache",
    ".ruff_cache",
}


def should_skip(path: Path) -> bool:
    if any(part in SKIP_PARTS for part in path.parts):
        return True
    # Lockfiles and minified bundles are generated; linting them helps nobody.
    return path.name.endswith((".min.js", ".lock", ".map"))


def handler(event: dict) -> dict | None:
    raw = tool_path(event)
    if not raw:
        return None

    path = Path(raw)
    if not path.is_file() or should_skip(path):
        return None

    findings = check(path)
    if not findings:
        return None

    body = "\n\n".join(findings)
    return context(
        "PostToolUse",
        f"Quality check on {path.name}:\n\n{body}\n\n"
        "Fix it now if it belongs to your change. If it is pre-existing, leave it "
        "and do not mention it again.",
    )


if __name__ == "__main__":
    run(handler)
