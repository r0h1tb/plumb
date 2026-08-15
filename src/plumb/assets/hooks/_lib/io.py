"""Hook I/O — read the event, emit a response, never take the session down.

Every Plumb hook wraps its work in :func:`run`. A hook that raises, hangs, or
writes malformed JSON degrades the session it was supposed to help, so the
contract here is absolute: **exit 0, always.** A broken quality gate is a quality
gate that silently does nothing, which is the correct failure direction.
"""

from __future__ import annotations

import json
import sys
from collections.abc import Callable
from typing import Any, TypeAlias

# The hook wire format, both directions. Claude Code sends and receives JSON
# objects whose exact shape varies by event, so `Any` values are honest here —
# what matters is that both ends agree it is a JSON object.
Event: TypeAlias = dict[str, Any]
Response: TypeAlias = dict[str, Any]

# Hooks run on every matching tool call. Anything slower than this is worse than
# the problem it solves, so checkers are expected to enforce their own timeouts.
DEFAULT_TIMEOUT = 8.0


def read_event() -> Event:
    """Parse the hook payload from stdin. Returns ``{}`` on anything unexpected."""
    try:
        raw = sys.stdin.read()
    except (OSError, ValueError):
        return {}
    if not raw.strip():
        return {}
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return {}
    return data if isinstance(data, dict) else {}


def emit(payload: Response) -> None:
    """Write a hook response as a single JSON line."""
    sys.stdout.write(json.dumps(payload))
    sys.stdout.flush()


def context(event_name: str, text: str) -> Response:
    """Build an ``additionalContext`` response — advisory, never blocking.

    This is the shape Plumb uses for essentially everything. The agent sees the
    text and decides what to do; nothing is prevented.
    """
    return {
        "hookSpecificOutput": {
            "hookEventName": event_name,
            "additionalContext": text,
        }
    }


def block(reason: str) -> Response:
    """Build a Stop-hook response that keeps the session going.

    Used in exactly one place — the stop guard — and only when the session is
    mid-run against a contract the user is expecting to see finished.
    """
    return {"decision": "block", "reason": reason}


def run(handler: Callable[[Event], Response | None]) -> None:
    """Execute ``handler`` against the stdin event and emit whatever it returns.

    Swallows every exception on purpose — see the module docstring.
    """
    try:
        result = handler(read_event())
    except Exception:  # noqa: BLE001 - a hook must never break the session
        return
    if result:
        emit(result)


def tool_path(event: Event) -> str:
    """Extract the edited file path from a Write/Edit event, or ``""``."""
    tool_input = event.get("tool_input") or {}
    if not isinstance(tool_input, dict):
        return ""
    return str(tool_input.get("file_path") or "")
