"""Non-destructive merge into ``settings.json``.

Two rules govern every write in this module:

1. **A value you already set is yours.** If a key exists, Plumb leaves it alone
   and reports the divergence. It never "corrects" your ``defaultMode``, your
   model, or your status line back to its own preference on every update.
2. **Everything Plumb adds is recorded.** Added key paths go into the install
   manifest so uninstall subtracts exactly what was added and nothing else.

Hook entries are handled separately from scalars: they live in lists, so
identity is by command string rather than by key path. Every Plumb hook command
contains :data:`HOOK_MARKER`, which is how uninstall finds ours among yours.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

# Present in every hook command Plumb registers. Uninstall greps for it.
HOOK_MARKER = "plumb/hooks/"


class SettingsError(Exception):
    """Raised when settings.json exists but cannot be parsed."""


def load(path: Path) -> dict[str, Any]:
    """Read settings.json, returning ``{}`` when absent.

    A corrupt file raises rather than being silently replaced — clobbering a
    settings file we could not read would destroy configuration we never saw.
    """
    if not path.is_file():
        return {}
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise SettingsError(f"cannot read {path}: {exc}") from exc
    if not raw.strip():
        return {}
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise SettingsError(
            f"{path} is not valid JSON ({exc}). Plumb will not overwrite a settings "
            "file it cannot parse — fix or move it, then re-run."
        ) from exc
    if not isinstance(data, dict):
        raise SettingsError(f"{path}: expected a JSON object at the top level")
    return data


def dump(path: Path, data: dict[str, Any]) -> None:
    """Write settings.json atomically with stable formatting."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def merge(
    current: dict[str, Any],
    incoming: dict[str, Any],
    _prefix: tuple[str, ...] = (),
) -> tuple[dict[str, Any], list[list[str]], list[list[str]]]:
    """Deep-merge ``incoming`` into ``current`` without overwriting.

    Returns ``(merged, added, skipped)`` where ``added`` and ``skipped`` are lists
    of key paths. ``skipped`` means the key already had a different value — that
    is a report line, not an error.
    """
    merged = dict(current)
    added: list[list[str]] = []
    skipped: list[list[str]] = []

    for key, value in incoming.items():
        path = (*_prefix, key)

        if key not in merged:
            merged[key] = value
            added.append(list(path))
            continue

        existing = merged[key]

        if isinstance(existing, dict) and isinstance(value, dict):
            sub_merged, sub_added, sub_skipped = merge(existing, value, path)
            merged[key] = sub_merged
            added.extend(sub_added)
            skipped.extend(sub_skipped)
            continue

        if existing != value:
            skipped.append(list(path))

    return merged, added, skipped


def prune(data: dict[str, Any], key_paths: list[list[str]]) -> dict[str, Any]:
    """Remove the given key paths, dropping containers that become empty."""
    result = json.loads(json.dumps(data))  # cheap deep copy; settings are small

    for key_path in key_paths:
        node = result
        parents: list[tuple[dict[str, Any], str]] = []
        for key in key_path[:-1]:
            if not isinstance(node, dict) or key not in node:
                node = None  # type: ignore[assignment]
                break
            parents.append((node, key))
            node = node[key]

        if not isinstance(node, dict):
            continue
        node.pop(key_path[-1], None)

        for parent, key in reversed(parents):
            if isinstance(parent.get(key), dict) and not parent[key]:
                parent.pop(key)

    return result


# -- hooks ---------------------------------------------------------------


def install_hooks(current: dict[str, Any], hook_spec: dict[str, list[dict[str, Any]]]) -> dict[str, Any]:
    """Append Plumb hook groups to ``settings["hooks"]`` idempotently.

    Re-running install replaces Plumb's own groups rather than stacking a second
    copy — identity is the presence of :data:`HOOK_MARKER` in a command string.
    User-authored groups in the same event are preserved and stay first.
    """
    result = json.loads(json.dumps(current))
    hooks = result.setdefault("hooks", {})

    for event, groups in hook_spec.items():
        existing = hooks.get(event, [])
        user_groups = [g for g in existing if not _is_plumb_group(g)]
        hooks[event] = user_groups + json.loads(json.dumps(groups))

    return result


def remove_hooks(current: dict[str, Any]) -> tuple[dict[str, Any], int]:
    """Strip every Plumb hook group. Returns ``(settings, removed_count)``."""
    result = json.loads(json.dumps(current))
    hooks = result.get("hooks")
    if not isinstance(hooks, dict):
        return result, 0

    removed = 0
    for event in list(hooks):
        groups = hooks.get(event, [])
        if not isinstance(groups, list):
            continue
        kept = [g for g in groups if not _is_plumb_group(g)]
        removed += len(groups) - len(kept)
        if kept:
            hooks[event] = kept
        else:
            hooks.pop(event)

    if not hooks:
        result.pop("hooks", None)

    return result, removed


def _is_plumb_group(group: Any) -> bool:
    if not isinstance(group, dict):
        return False
    for entry in group.get("hooks", []):
        if isinstance(entry, dict) and HOOK_MARKER in str(entry.get("command", "")):
            return True
    return False
