"""Install and uninstall Plumb's assets into a Claude config directory.

The install is a pure function of the assets directory plus the target's current
state, so re-running it is safe and converges. Nothing here shells out, downloads,
or requires network access.

What lands where::

    <config>/skills/<name>/SKILL.md   compiled from fragments (Claude reads natively)
    <config>/agents/plumb-*.md        review subagents
    <config>/plumb/rules/*.md         standards, read on demand
    <config>/plumb/hooks/*.py         the enforcement layer
    <config>/CLAUDE.md                a delimited, Plumb-managed index block
    <config>/settings.json            merged, never overwritten
    <config>/.plumb-manifest.json     the record that makes uninstall exact
"""

from __future__ import annotations

import json
import shutil
from dataclasses import dataclass, field
from pathlib import Path

from . import paths
from .__about__ import __version__
from .compiler import BuildError, compile_skill, discover
from .manifest import MANIFEST_FILENAME, FileState, InstallManifest, classify
from .rules import build_index_block
from .settings import dump as dump_settings
from .settings import install_hooks, load, merge, prune, remove_hooks


@dataclass
class Report:
    """Everything a caller needs to print a useful summary."""

    actions: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)
    kept: list[str] = field(default_factory=list)

    def act(self, msg: str) -> None:
        self.actions.append(msg)

    def warn(self, msg: str) -> None:
        self.warnings.append(msg)


def _write(path: Path, content: str, dry_run: bool) -> None:
    if dry_run:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(content, encoding="utf-8")
    tmp.replace(path)


# -- install -------------------------------------------------------------


def install(config_dir: Path, dry_run: bool = False) -> Report:
    """Install every shipped asset into ``config_dir``."""
    report = Report()
    assets = paths.assets_dir()
    manifest = InstallManifest()
    manifest.stamp(__version__)

    # Carry forward settings ownership from a previous install. On a re-install the
    # fragment's keys already hold our values, so `merge` reports them as neither
    # added nor conflicting — without this, the second install would forget which
    # keys it owns and uninstall would leave them behind.
    previous = InstallManifest.load(config_dir)
    if previous is not None:
        manifest.settings_keys = [list(k) for k in previous.settings_keys]

    _install_skills(assets, config_dir, manifest, report, dry_run)
    _install_flat(assets / "agents", config_dir, paths.AGENTS_SUBDIR, "agent", manifest, report, dry_run)
    _install_flat(assets / "rules", config_dir, paths.RULES_SUBDIR, "rule", manifest, report, dry_run)
    _install_hooks_tree(assets / "hooks", config_dir, paths.HOOKS_SUBDIR, manifest, report, dry_run)
    _install_memory_block(assets, config_dir, report, dry_run)
    _install_settings(assets, config_dir, manifest, report, dry_run)

    if not dry_run:
        manifest.save(config_dir)
        report.act(f"wrote {MANIFEST_FILENAME}")

    return report


def _install_skills(
    assets: Path, config_dir: Path, manifest: InstallManifest, report: Report, dry_run: bool
) -> None:
    for skill_dir in discover(assets / "skills"):
        try:
            compiled = compile_skill(skill_dir)
        except BuildError as exc:
            report.warn(f"skipped {skill_dir.name}: {exc}")
            continue

        if compiled.errors:
            for finding in compiled.errors:
                report.warn(f"{skill_dir.name}: {finding.message}")
            continue

        for finding in compiled.warnings:
            report.warn(f"{skill_dir.name}: {finding.message}")

        rel = f"{paths.SKILLS_SUBDIR}/{compiled.name}/SKILL.md"
        _write(config_dir / rel, compiled.text, dry_run)
        manifest.record(rel, compiled.text, "skill")
        report.act(f"skill  /{compiled.name}")


def _install_flat(
    src: Path,
    config_dir: Path,
    subdir: str,
    kind: str,
    manifest: InstallManifest,
    report: Report,
    dry_run: bool,
) -> None:
    """Copy every ``*.md`` in ``src`` to ``<config_dir>/<subdir>/``."""
    if not src.is_dir():
        return
    for path in sorted(src.glob("*.md")):
        content = path.read_text(encoding="utf-8")
        rel = f"{subdir}/{path.name}"
        _write(config_dir / rel, content, dry_run)
        manifest.record(rel, content, kind)
        report.act(f"{kind:6} {path.name}")


def _install_hooks_tree(
    src: Path,
    config_dir: Path,
    subdir: str,
    manifest: InstallManifest,
    report: Report,
    dry_run: bool,
) -> None:
    """Copy the hook tree, preserving its internal package layout."""
    if not src.is_dir():
        return
    count = 0
    for path in sorted(src.rglob("*.py")):
        rel = f"{subdir}/{path.relative_to(src).as_posix()}"
        content = path.read_text(encoding="utf-8")
        _write(config_dir / rel, content, dry_run)
        manifest.record(rel, content, "hook")
        count += 1
    if count:
        report.act(f"hooks  {count} script(s)")


def _install_memory_block(assets: Path, config_dir: Path, report: Report, dry_run: bool) -> None:
    """Insert or refresh the Plumb block inside ``CLAUDE.md``.

    The block is delimited, so a user's own memory file is preserved verbatim
    around it and uninstall can excise exactly the managed region.
    """
    # Render paths against the directory we are actually installing into, not a
    # hardcoded ~/.claude — otherwise every rule link 404s under CLAUDE_CONFIG_DIR.
    home_default = Path.home() / ".claude"
    display_root = "~/.claude" if config_dir.resolve() == home_default.resolve() else str(config_dir)
    block = build_index_block(assets / "rules", display_root)
    path = paths.memory_path(config_dir)
    existing = path.read_text(encoding="utf-8") if path.is_file() else ""

    updated = replace_block(existing, block)
    if updated == existing:
        report.skipped.append("CLAUDE.md (already current)")
        return

    _write(path, updated, dry_run)
    report.act("CLAUDE.md rule index")


def replace_block(document: str, block: str) -> str:
    """Insert ``block`` into ``document``, replacing any previous Plumb block."""
    begin, end = paths.BLOCK_BEGIN, paths.BLOCK_END
    wrapped = f"{begin}\n{block.strip()}\n{end}"

    if begin in document and end in document:
        head = document.split(begin, 1)[0]
        tail = document.split(end, 1)[1]
        return (head.rstrip() + "\n\n" + wrapped + "\n" + tail.lstrip("\n")).strip() + "\n"

    if not document.strip():
        return wrapped + "\n"
    return document.rstrip() + "\n\n" + wrapped + "\n"


def strip_block(document: str) -> str:
    """Remove the Plumb block, leaving the rest of the document untouched."""
    begin, end = paths.BLOCK_BEGIN, paths.BLOCK_END
    if begin not in document or end not in document:
        return document
    head = document.split(begin, 1)[0]
    tail = document.split(end, 1)[1]
    return (head.rstrip() + "\n" + tail.lstrip("\n")).strip() + "\n"


def _install_settings(
    assets: Path, config_dir: Path, manifest: InstallManifest, report: Report, dry_run: bool
) -> None:
    fragment_path = assets / "settings.fragment.json"
    hooks_path = assets / "hooks" / "hooks.json"
    target = paths.settings_path(config_dir)
    current = load(target)

    if fragment_path.is_file():
        fragment = json.loads(fragment_path.read_text(encoding="utf-8"))
        current, added, skipped = merge(current, fragment)
        for key_path in added:
            manifest.record_setting(key_path)
        if added:
            report.act(f"settings +{len(added)} key(s)")
        for key_path in skipped:
            report.kept.append(f"settings.{'.'.join(key_path)} (yours)")

    if hooks_path.is_file():
        spec = json.loads(hooks_path.read_text(encoding="utf-8"))
        hook_home = str(config_dir / paths.HOOKS_SUBDIR)
        rendered = json.loads(json.dumps(spec).replace("{{HOOKS}}", hook_home))
        current = install_hooks(current, rendered)
        report.act(f"hooks  {sum(len(v) for v in rendered.values())} group(s) registered")

    if not dry_run:
        dump_settings(target, current)


# -- uninstall -----------------------------------------------------------


def uninstall(config_dir: Path, dry_run: bool = False, force: bool = False) -> Report:
    """Remove exactly what the manifest says Plumb installed."""
    report = Report()
    manifest = InstallManifest.load(config_dir)

    if manifest is None:
        report.warn("no Plumb install manifest found — nothing to remove")
        return report

    for state in classify(manifest, config_dir):
        target = config_dir / state.rel_path
        if state.status == "missing":
            continue
        if state.status == "modified" and not force:
            report.kept.append(f"{state.rel_path} (edited since install)")
            continue
        if not dry_run:
            target.unlink(missing_ok=True)
        report.act(f"removed {state.rel_path}")

    if not dry_run:
        _prune_empty_dirs(config_dir)

    settings_file = paths.settings_path(config_dir)
    if settings_file.is_file():
        current = load(settings_file)
        current, removed = remove_hooks(current)
        current = prune(current, manifest.settings_keys)
        if not dry_run:
            dump_settings(settings_file, current)
        report.act(f"settings -{len(manifest.settings_keys)} key(s), -{removed} hook group(s)")

    memory_file = paths.memory_path(config_dir)
    if memory_file.is_file():
        doc = memory_file.read_text(encoding="utf-8")
        stripped = strip_block(doc)
        if stripped != doc:
            if not dry_run:
                if stripped.strip():
                    _write(memory_file, stripped, dry_run)
                else:
                    memory_file.unlink()
            report.act("CLAUDE.md block removed")

    if not dry_run:
        (config_dir / MANIFEST_FILENAME).unlink(missing_ok=True)

    return report


def _prune_empty_dirs(config_dir: Path) -> None:
    """Drop directories Plumb created once they are empty. Never touches others."""
    # Hooks run as scripts and import each other, so CPython leaves __pycache__
    # behind. It is a byproduct of our own files, so removing it is in scope —
    # and leaving it would keep the hooks tree permanently non-empty.
    hooks_dir = config_dir / paths.HOOKS_SUBDIR
    if hooks_dir.is_dir():
        for cache in sorted(hooks_dir.rglob("__pycache__"), reverse=True):
            if not cache.is_dir():
                continue
            for pyc in cache.glob("*.pyc"):
                pyc.unlink(missing_ok=True)
            if not any(cache.iterdir()):
                cache.rmdir()

    for sub in (paths.HOOKS_SUBDIR, paths.RULES_SUBDIR, paths.PLUMB_SUBDIR):
        path = config_dir / sub
        if not path.is_dir():
            continue
        for child in sorted(path.rglob("*"), reverse=True):
            if child.is_dir() and not any(child.iterdir()):
                child.rmdir()
        if not any(path.iterdir()):
            path.rmdir()

    skills = config_dir / paths.SKILLS_SUBDIR
    if skills.is_dir():
        for child in sorted(skills.iterdir()):
            if child.is_dir() and not any(child.iterdir()):
                child.rmdir()


# -- status --------------------------------------------------------------


def status(config_dir: Path) -> tuple[InstallManifest | None, list[FileState]]:
    manifest = InstallManifest.load(config_dir)
    if manifest is None:
        return None, []
    return manifest, classify(manifest, config_dir)


def doctor(config_dir: Path) -> Report:
    """Diagnose the environment and the current install."""
    report = Report()

    if not config_dir.exists():
        report.warn(f"{config_dir} does not exist — is Claude Code installed?")
    else:
        report.act(f"config dir {config_dir}")

    if shutil.which("claude") is None:
        report.warn("`claude` is not on PATH — Plumb installs assets but cannot verify them")
    else:
        report.act("claude CLI found")

    manifest = InstallManifest.load(config_dir)
    if manifest is None:
        report.warn("Plumb is not installed here (no manifest)")
        return report

    report.act(f"Plumb {manifest.version} installed {manifest.installed_at}")
    states = classify(manifest, config_dir)
    modified = [s for s in states if s.status == "modified"]
    missing = [s for s in states if s.status == "missing"]

    for state in modified:
        report.kept.append(f"{state.rel_path} (edited — `plumb install` will overwrite)")
    for state in missing:
        report.warn(f"{state.rel_path} is missing — re-run `plumb install`")

    if not modified and not missing:
        report.act(f"all {len(states)} installed files match the manifest")

    settings_file = paths.settings_path(config_dir)
    if settings_file.is_file():
        data = load(settings_file)
        mode = data.get("permissions", {}).get("defaultMode")
        if mode == "bypassPermissions":
            report.warn(
                "settings.json sets defaultMode=bypassPermissions. Plumb never sets this — "
                "something else did. Claude will execute without asking."
            )
        else:
            report.act(f"permission mode: {mode or 'default'}")

    return report
