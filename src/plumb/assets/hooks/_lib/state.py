"""Cross-process marker files for once-per-session behaviour.

Every hook invocation is a **separate process**, so anything a hook wants to
remember between calls has to live on disk. In particular ``hash()`` is useless
here: Python randomises string hashing per process, so a marker keyed on
``hash(session)`` gets a different filename on every single invocation and the
"only once" logic silently never fires.

Keys are therefore hashed with :mod:`hashlib`, which is stable across processes,
machines and runs.
"""

from __future__ import annotations

import hashlib
import os
import tempfile
import time
from pathlib import Path

PREFIX = "plumb"
# Markers older than this are from a previous day's sessions; ignore and refresh.
DEFAULT_TTL = 12 * 3600


def _key(*parts: str) -> str:
    digest = hashlib.sha256("\x00".join(parts).encode("utf-8")).hexdigest()
    return digest[:16]


def marker_path(kind: str, *parts: str) -> Path:
    """Deterministic per-user marker path for ``kind`` and ``parts``."""
    try:
        uid = os.getuid()
    except AttributeError:  # pragma: no cover - non-POSIX
        uid = 0
    return Path(tempfile.gettempdir()) / f"{PREFIX}-{kind}-{uid}-{_key(*parts)}"


def seen(kind: str, *parts: str, ttl: float = DEFAULT_TTL) -> bool:
    """True if this marker was already set within ``ttl``; sets it either way.

    Returns ``False`` the first time and ``True`` thereafter, so the caller reads
    as ``if seen(...): return``.
    """
    path = marker_path(kind, *parts)
    now = time.time()

    try:
        if path.exists() and now - path.stat().st_mtime < ttl:
            return True
    except OSError:
        return False  # cannot tell → behave as if unseen, which is the safe way round

    try:
        path.touch()
    except OSError:
        pass
    return False


def recent(kind: str, *parts: str, window: float) -> bool:
    """True if this marker was touched within ``window`` seconds; touches it after.

    Unlike :func:`seen`, this is about *recency* rather than "ever" — used for the
    double-stop escape hatch.
    """
    path = marker_path(kind, *parts)
    now = time.time()

    was_recent = False
    try:
        if path.exists():
            was_recent = now - path.stat().st_mtime < window
    except OSError:
        return False

    try:
        path.touch()
    except OSError:
        pass
    return was_recent
