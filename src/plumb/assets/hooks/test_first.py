#!/usr/bin/env python3
"""PostToolUse(Write|Edit) — nudge toward a test when source is written without one.

Deliberately a *nudge*. Real TDD enforcement requires knowing whether a failing
test existed a moment ago, which a stateless per-edit hook cannot know without
running the suite on every keystroke — far too slow, and wrong often enough to be
resented.

What this can do reliably is notice that a source module has **no test file at
all**, which is the case actually worth flagging. It fires once per file per
session; a reminder repeated on every edit stops being read by the third time.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _lib.io import context, run, tool_path  # noqa: E402
from _lib.project import find_root  # noqa: E402
from _lib.state import seen  # noqa: E402

# suffix -> the filenames that would count as this module's test
TEST_PATTERNS: dict[str, tuple[str, ...]] = {
    ".py": ("test_{stem}.py", "{stem}_test.py"),
    ".ts": ("{stem}.test.ts", "{stem}.spec.ts"),
    ".tsx": ("{stem}.test.tsx", "{stem}.spec.tsx"),
    ".js": ("{stem}.test.js", "{stem}.spec.js"),
    ".jsx": ("{stem}.test.jsx", "{stem}.spec.jsx"),
    ".go": ("{stem}_test.go",),
    ".rs": (),  # Rust convention is in-file #[cfg(test)] — nothing to look for
}

SKIP_PARTS = {
    "node_modules",
    ".venv",
    "venv",
    "dist",
    "build",
    "target",
    "__pycache__",
    "migrations",
    "vendor",
    ".next",
}

# Files that exist to be configuration or glue, where a unit test is not the norm.
SKIP_STEMS = {"__init__", "conftest", "setup", "index", "main", "types", "constants"}


def is_test_file(path: Path) -> bool:
    name = path.name
    return (
        name.startswith("test_")
        or "_test." in name
        or ".test." in name
        or ".spec." in name
        or "tests" in path.parts
    )


def has_test(path: Path) -> bool:
    """True when a plausible test file for ``path`` exists anywhere in the repo."""
    patterns = TEST_PATTERNS.get(path.suffix)
    if not patterns:
        return True  # nothing to look for → never nag

    names = {p.format(stem=path.stem) for p in patterns}

    # Cheap pass: same directory, and the conventional sibling test tree.
    root = find_root(path) or path.parent
    candidates = [path.parent, path.parent / "tests", path.parent / "__tests__", root / "tests"]
    for directory in candidates:
        if any((directory / name).exists() for name in names):
            return True

    # Thorough pass, bounded: the repo may keep tests in a mirrored tree.
    try:
        for name in names:
            if next(root.rglob(name), None) is not None:
                return True
    except (OSError, ValueError):
        return True  # cannot tell → stay quiet

    return False


def handler(event: dict) -> dict | None:
    raw = tool_path(event)
    if not raw:
        return None

    path = Path(raw)
    if not path.is_file():
        return None
    if any(part in SKIP_PARTS for part in path.parts):
        return None
    if path.stem in SKIP_STEMS or is_test_file(path):
        return None
    if path.suffix not in TEST_PATTERNS:
        return None
    if has_test(path):
        return None

    # One nudge per file per session — the second one is nagging.
    if seen("testfirst", str(event.get("session_id", "")), str(path)):
        return None

    return context(
        "PostToolUse",
        f"No test file exists for `{path.name}`.\n\n"
        "If this edit added behaviour, write the test now — after the fact it will "
        "pass on the first run and you will never learn whether it can fail. "
        "If a test genuinely does not apply here, carry on; this will not ask again.",
    )


if __name__ == "__main__":
    run(handler)
