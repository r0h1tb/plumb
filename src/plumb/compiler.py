"""Compile a fragment-authored skill into a single SKILL.md.

A skill is a directory:

    my-skill/
    ├── skill.json      # metadata + ordered step list  (the contract)
    ├── body.md         # orchestrator prose, no frontmatter
    └── steps/
        ├── 01-first.md
        └── 02-second.md

Why fragments instead of one big SKILL.md: a 15k-word skill is unreviewable as a
single file. Split into steps, a diff shows *which phase changed*, and a step can
be replaced by a downstream user without forking the whole skill.

Why metadata lives in ``skill.json`` rather than in the markdown frontmatter:
frontmatter inside prose cannot be validated before it reaches the agent. Here the
compiler owns frontmatter emission, so a missing description or a blown budget is
a build failure rather than a skill that silently never triggers.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

MANIFEST_NAME = "skill.json"
BODY_NAME = "body.md"
STEPS_DIR = "steps"

# Claude Code loads every skill's frontmatter into the system prompt on every
# turn, so description length is a real per-turn tax. 1024 chars is generous for
# a trigger-rich description and still cheap across a few dozen skills.
DESCRIPTION_BUDGET = 1024
NAME_PATTERN = re.compile(r"^[a-z][a-z0-9-]{0,63}$")


class BuildError(Exception):
    """Raised when a skill cannot be compiled. Message is user-facing."""


@dataclass
class Finding:
    """A lint result. ``level`` is ``"error"`` or ``"warn"``."""

    level: str
    message: str

    def __str__(self) -> str:  # pragma: no cover - trivial
        mark = "error" if self.level == "error" else "warn "
        return f"{mark}  {self.message}"


@dataclass
class CompiledSkill:
    name: str
    text: str
    digest: str
    findings: list[Finding] = field(default_factory=list)

    @property
    def errors(self) -> list[Finding]:
        return [f for f in self.findings if f.level == "error"]

    @property
    def warnings(self) -> list[Finding]:
        return [f for f in self.findings if f.level == "warn"]


def canonicalize(text: str) -> str:
    """Normalise text so cosmetic edits never register as content drift.

    Applied before hashing *and* before writing, so a file written by Plumb
    always re-hashes to the digest Plumb recorded for it.
    """
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = "\n".join(line.rstrip() for line in text.split("\n"))
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip() + "\n"


def digest_of(text: str) -> str:
    """Content hash of already-canonical text. Used for drift detection."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def _read(path: Path, what: str) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise BuildError(f"{what} not found: {path}") from None
    except OSError as exc:
        raise BuildError(f"cannot read {what} {path}: {exc}") from exc


def load_manifest(skill_dir: Path) -> dict[str, Any]:
    """Read and structurally validate ``skill.json``."""
    path = skill_dir / MANIFEST_NAME
    raw = _read(path, "manifest")
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise BuildError(f"invalid JSON in {path}: {exc}") from exc

    if not isinstance(data, dict):
        raise BuildError(f"{path}: manifest must be a JSON object")

    for key in ("schema", "name", "description", "steps"):
        if key not in data:
            raise BuildError(f"{path}: missing required key '{key}'")

    if data["schema"] != 1:
        raise BuildError(f"{path}: unsupported schema version {data['schema']!r} (expected 1)")

    if not isinstance(data["name"], str) or not NAME_PATTERN.match(data["name"]):
        raise BuildError(
            f"{path}: name must be lowercase kebab-case, got {data['name']!r}. "
            "It becomes a directory name and a slash-command, so the charset is not negotiable."
        )

    steps = data["steps"]
    if not isinstance(steps, list) or not steps:
        raise BuildError(f"{path}: 'steps' must be a non-empty list")

    seen: set[str] = set()
    for i, step in enumerate(steps):
        if not isinstance(step, dict):
            raise BuildError(f"{path}: steps[{i}] must be an object")
        for key in ("id", "file"):
            if key not in step:
                raise BuildError(f"{path}: steps[{i}] missing '{key}'")
        if step["id"] in seen:
            raise BuildError(f"{path}: duplicate step id {step['id']!r}")
        seen.add(step["id"])

    return data


def _render_frontmatter(manifest: dict[str, Any]) -> str:
    """Emit YAML frontmatter from validated manifest fields.

    Hand-rolled rather than via PyYAML because Plumb has no runtime deps and the
    field set here is closed: three scalars and one bool, all of which we control.
    """
    lines = ["---", f"name: {manifest['name']}"]

    desc = " ".join(str(manifest["description"]).split())
    lines.append(f"description: {json.dumps(desc)}")

    hint = manifest.get("argument_hint")
    if hint:
        lines.append(f"argument-hint: {json.dumps(str(hint))}")

    if manifest.get("user_invocable", True):
        lines.append("user-invocable: true")

    lines.append("---")
    return "\n".join(lines)


def lint(skill_dir: Path, manifest: dict[str, Any]) -> list[Finding]:
    """Checks that do not stop a build but usually mean something is wrong."""
    findings: list[Finding] = []
    desc = " ".join(str(manifest["description"]).split())

    if len(desc) > DESCRIPTION_BUDGET:
        findings.append(
            Finding(
                "error",
                f"description is {len(desc)} chars, budget is {DESCRIPTION_BUDGET}. "
                "It loads every turn — trim it.",
            )
        )
    elif len(desc) < 40:
        findings.append(
            Finding(
                "warn",
                f"description is only {len(desc)} chars. Claude decides whether to load this "
                "skill from the description alone — say what it does AND when to reach for it.",
            )
        )

    if "use when" not in desc.lower() and "use for" not in desc.lower():
        findings.append(
            Finding(
                "warn",
                "description has no explicit trigger phrase ('Use when …'). Skills that only "
                "describe themselves get loaded less reliably than skills that name their cue.",
            )
        )

    # A step file on disk that no manifest entry points at is almost always an
    # edit someone forgot to register — it silently never reaches the agent.
    steps_dir = skill_dir / STEPS_DIR
    if steps_dir.is_dir():
        referenced = {(skill_dir / s["file"]).resolve() for s in manifest["steps"]}
        for orphan in sorted(steps_dir.glob("*.md")):
            if orphan.resolve() not in referenced:
                findings.append(
                    Finding("warn", f"{orphan.name} exists but no step references it — dead fragment")
                )

    for step in manifest["steps"]:
        text = (skill_dir / step["file"]).read_text(encoding="utf-8")
        if not text.strip():
            findings.append(Finding("error", f"step {step['id']!r} is empty"))

    return findings


def compile_skill(skill_dir: Path) -> CompiledSkill:
    """Compile ``skill_dir`` into a :class:`CompiledSkill`.

    Raises :class:`BuildError` for structural problems. Lint findings ride along
    on the result so a caller can decide whether warnings are fatal.
    """
    skill_dir = Path(skill_dir)
    if not skill_dir.is_dir():
        raise BuildError(f"not a directory: {skill_dir}")

    manifest = load_manifest(skill_dir)

    parts = [_render_frontmatter(manifest), _read(skill_dir / BODY_NAME, "body")]
    for step in manifest["steps"]:
        parts.append(_read(skill_dir / step["file"], f"step {step['id']!r}"))

    text = canonicalize("\n\n".join(parts))
    return CompiledSkill(
        name=manifest["name"],
        text=text,
        digest=digest_of(text),
        findings=lint(skill_dir, manifest),
    )


def write_skill(skill_dir: Path, out_dir: Path) -> CompiledSkill:
    """Compile and write ``<out_dir>/<name>/SKILL.md`` atomically."""
    compiled = compile_skill(skill_dir)
    if compiled.errors:
        joined = "\n  ".join(str(f) for f in compiled.errors)
        raise BuildError(f"{skill_dir.name} failed lint:\n  {joined}")

    target_dir = out_dir / compiled.name
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / "SKILL.md"

    tmp = target.with_suffix(".md.tmp")
    tmp.write_text(compiled.text, encoding="utf-8")
    tmp.replace(target)
    return compiled


def discover(root: Path) -> list[Path]:
    """Every directory under ``root`` that holds a ``skill.json``."""
    root = Path(root)
    if not root.is_dir():
        return []
    return sorted(p.parent for p in root.glob(f"*/{MANIFEST_NAME}"))
