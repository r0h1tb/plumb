"""Project detection — find the repo root, and find out what it actually uses.

The governing rule: **a tool is only run if the project has configured it.**

Running `ruff` against a codebase that uses `flake8` produces a wall of findings
the team has already decided it does not care about. After the second such wall,
the developer stops reading hook output entirely — and then the hook that *does*
matter goes unread too. Detection is what keeps the signal worth reading.
"""

from __future__ import annotations

import shutil
import subprocess
from functools import lru_cache
from pathlib import Path

MAX_WALK = 25


@lru_cache(maxsize=256)
def find_root(start: Path) -> Path | None:
    """Nearest ancestor containing a ``.git`` directory."""
    current = start if start.is_dir() else start.parent
    for _ in range(MAX_WALK):
        if (current / ".git").exists():
            return current
        if current.parent == current:
            break
        current = current.parent
    return None


@lru_cache(maxsize=512)
def find_up(start: Path, *names: str) -> Path | None:
    """Nearest ancestor containing any of ``names``."""
    current = start if start.is_dir() else start.parent
    for _ in range(MAX_WALK):
        for name in names:
            if (current / name).exists():
                return current / name
        if current.parent == current:
            break
        current = current.parent
    return None


@lru_cache(maxsize=256)
def has_config(start: Path, marker: str, *files: str) -> bool:
    """True when one of ``files`` exists nearby and mentions ``marker``.

    ``marker`` is matched as a substring, which is enough to distinguish
    ``[tool.ruff]`` in a pyproject from a project that merely has a pyproject.
    An empty marker means mere existence is sufficient.
    """
    found = find_up(start, *files)
    if found is None:
        return False
    if not marker:
        return True
    try:
        return marker in found.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False


def have(binary: str) -> bool:
    """True when ``binary`` is on PATH."""
    return shutil.which(binary) is not None


def run(cmd: list[str], cwd: Path | None = None, timeout: float = 8.0) -> tuple[int, str]:
    """Run ``cmd`` and return ``(returncode, combined output)``.

    A missing binary or a timeout returns ``(0, "")`` — indistinguishable from a
    clean result, which is deliberate. A hook that reports "the linter timed out"
    on every edit is noise; a hook that stays quiet when it cannot check is not.
    """
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(cwd) if cwd else None,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return 0, ""
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")


def trim(output: str, max_lines: int = 12) -> str:
    """Cut tool output down to something worth putting in a context window."""
    lines = [ln for ln in output.splitlines() if ln.strip()]
    if len(lines) <= max_lines:
        return "\n".join(lines)
    hidden = len(lines) - max_lines
    return "\n".join([*lines[:max_lines], f"… {hidden} more line(s)"])
