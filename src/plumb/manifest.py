"""Install manifest — the record that makes uninstall exact.

Every file Plumb writes into your Claude config directory is recorded here with
the hash of the bytes we wrote. Uninstall then has three cases per file:

  digest matches   → we wrote it, nobody touched it     → remove
  digest differs   → you edited it after we wrote it    → keep, and say so
  file missing     → already gone                       → nothing to do

That third-party rule is the whole point. A toolkit that installs into your home
directory and cannot tell its own files from yours has no business deleting
anything, so most of them either leak files forever or blow away your edits.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .compiler import digest_of

MANIFEST_FILENAME = ".plumb-manifest.json"
SCHEMA = 1


@dataclass
class InstallManifest:
    """What a given Plumb install put on disk."""

    version: str = "0.0.0"
    installed_at: str = ""
    # relative posix path -> {"digest": str, "kind": str}
    files: dict[str, dict[str, str]] = field(default_factory=dict)
    # JSON key paths Plumb added to settings.json, e.g. [["env", "PLUMB_HOME"]]
    settings_keys: list[list[str]] = field(default_factory=list)

    # -- serialisation ---------------------------------------------------

    def to_json(self) -> str:
        payload: dict[str, Any] = {
            "schema": SCHEMA,
            "version": self.version,
            "installed_at": self.installed_at,
            "files": self.files,
            "settings_keys": self.settings_keys,
        }
        return json.dumps(payload, indent=2, sort_keys=True) + "\n"

    @classmethod
    def from_json(cls, raw: str) -> InstallManifest:
        data = json.loads(raw)
        if data.get("schema") != SCHEMA:
            raise ValueError(f"unsupported manifest schema {data.get('schema')!r}")
        return cls(
            version=data.get("version", "0.0.0"),
            installed_at=data.get("installed_at", ""),
            files=data.get("files", {}),
            settings_keys=[list(k) for k in data.get("settings_keys", [])],
        )

    @classmethod
    def load(cls, config_dir: Path) -> InstallManifest | None:
        path = config_dir / MANIFEST_FILENAME
        if not path.is_file():
            return None
        try:
            return cls.from_json(path.read_text(encoding="utf-8"))
        except (OSError, ValueError, json.JSONDecodeError):
            return None

    def save(self, config_dir: Path) -> Path:
        path = config_dir / MANIFEST_FILENAME
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".json.tmp")
        tmp.write_text(self.to_json(), encoding="utf-8")
        tmp.replace(path)
        return path

    # -- recording -------------------------------------------------------

    def record(self, rel_path: str, content: str, kind: str) -> None:
        self.files[rel_path] = {"digest": digest_of(content), "kind": kind}

    def record_setting(self, key_path: list[str]) -> None:
        if key_path not in self.settings_keys:
            self.settings_keys.append(key_path)

    def stamp(self, version: str) -> None:
        self.version = version
        self.installed_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


# -- classification ------------------------------------------------------


@dataclass
class FileState:
    rel_path: str
    kind: str
    status: str  # "clean" | "modified" | "missing"


def classify(manifest: InstallManifest, config_dir: Path) -> list[FileState]:
    """Compare every recorded file against what is on disk right now."""
    states: list[FileState] = []
    for rel, meta in sorted(manifest.files.items()):
        path = config_dir / rel
        if not path.is_file():
            status = "missing"
        else:
            try:
                current = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                status = "modified"
            else:
                status = "clean" if digest_of(current) == meta["digest"] else "modified"
        states.append(FileState(rel_path=rel, kind=meta.get("kind", "file"), status=status))
    return states
