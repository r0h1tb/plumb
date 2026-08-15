"""``plumb`` — the command line entry point."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import installer, paths
from .__about__ import __version__
from .compiler import BuildError, compile_skill, discover, write_skill
from .scaffold import new_skill
from .settings import SettingsError

# Colour only when attached to a terminal — piped output stays clean.
_TTY = sys.stdout.isatty()


def _c(code: str, text: str) -> str:
    return f"\033[{code}m{text}\033[0m" if _TTY else text


def ok(text: str) -> str:
    return _c("32", text)


def warn(text: str) -> str:
    return _c("33", text)


def bad(text: str) -> str:
    return _c("31", text)


def dim(text: str) -> str:
    return _c("2", text)


def bold(text: str) -> str:
    return _c("1", text)


def _print_report(report: installer.Report, verb: str) -> None:
    for line in report.actions:
        print(f"  {ok('+')} {line}")
    for line in report.kept:
        print(f"  {dim('·')} {dim(line)}")
    for line in report.skipped:
        print(f"  {dim('·')} {dim(line)}")
    for line in report.warnings:
        print(f"  {warn('!')} {line}")
    print()
    print(f"{verb} — {len(report.actions)} change(s), {len(report.warnings)} warning(s)")


def _resolve_config_dir(args: argparse.Namespace) -> Path:
    if getattr(args, "config_dir", None):
        return Path(args.config_dir).expanduser().resolve()
    return paths.claude_config_dir()


# -- commands ------------------------------------------------------------


def cmd_install(args: argparse.Namespace) -> int:
    config_dir = _resolve_config_dir(args)
    print(f"{bold('plumb install')} → {config_dir}")
    if args.dry_run:
        print(dim("  (dry run — nothing will be written)"))
    print()
    report = installer.install(config_dir, dry_run=args.dry_run)
    _print_report(report, "installed" if not args.dry_run else "would install")
    if not args.dry_run:
        print()
        print("Restart any running Claude Code session to pick up the new hooks.")
        print(
            f"Then run {bold('/groundwork')} once in a project, and use "
            f"{bold('/land')}  {bold('/plan')}  {bold('/fix')} from there."
        )
    return 0


def cmd_uninstall(args: argparse.Namespace) -> int:
    config_dir = _resolve_config_dir(args)
    print(f"{bold('plumb uninstall')} → {config_dir}")
    if args.dry_run:
        print(dim("  (dry run — nothing will be removed)"))
    print()
    report = installer.uninstall(config_dir, dry_run=args.dry_run, force=args.force)
    _print_report(report, "removed" if not args.dry_run else "would remove")
    if report.kept and not args.force:
        print()
        print(dim("Files you edited were left in place. Use --force to remove them too."))
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    config_dir = _resolve_config_dir(args)
    manifest, states = installer.status(config_dir)

    if manifest is None:
        print(f"Plumb is not installed in {config_dir}")
        print(f"Run {bold('plumb install')} to set it up.")
        return 1

    print(f"{bold('Plumb')} {manifest.version}  {dim('installed ' + manifest.installed_at)}")
    print(f"{dim(str(config_dir))}")
    print()

    counts: dict[str, int] = {}
    for state in states:
        counts[state.kind] = counts.get(state.kind, 0) + 1
    summary = "  ".join(f"{n} {k}{'s' if n != 1 else ''}" for k, n in sorted(counts.items()))
    print(f"  {summary}")

    dirty = [s for s in states if s.status != "clean"]
    if dirty:
        print()
        for state in dirty:
            mark = warn("edited") if state.status == "modified" else bad("missing")
            print(f"  {mark}  {state.rel_path}")
    else:
        print(f"  {ok('all files match the manifest')}")
    return 0


def cmd_doctor(args: argparse.Namespace) -> int:
    config_dir = _resolve_config_dir(args)
    print(f"{bold('plumb doctor')}")
    print()
    report = installer.doctor(config_dir)
    for line in report.actions:
        print(f"  {ok('ok')}   {line}")
    for line in report.kept:
        print(f"  {dim('note')} {dim(line)}")
    for line in report.warnings:
        print(f"  {warn('warn')} {line}")
    print()
    return 1 if report.warnings else 0


def cmd_build(args: argparse.Namespace) -> int:
    targets = [Path(t) for t in args.skill] if args.skill else discover(paths.assets_dir() / "skills")
    if not targets:
        print("no skills found")
        return 1

    out_dir = Path(args.out).expanduser() if args.out else None
    failures = 0

    for skill_dir in targets:
        try:
            compiled = write_skill(skill_dir, out_dir) if out_dir else compile_skill(skill_dir)
        except BuildError as exc:
            print(f"  {bad('FAIL')} {skill_dir.name}: {exc}")
            failures += 1
            continue

        words = len(compiled.text.split())
        status = bad("FAIL") if compiled.errors else (warn("WARN") if compiled.warnings else ok(" OK "))
        print(f"  {status} {compiled.name:<14} {words:>6} words  {dim(compiled.digest)}")
        for finding in compiled.findings:
            colour = bad if finding.level == "error" else warn
            print(f"         {colour(finding.level)}: {finding.message}")
        failures += len(compiled.errors)

    print()
    if out_dir:
        print(f"wrote {len(targets) - failures} skill(s) to {out_dir}")
    return 1 if failures else 0


def cmd_new(args: argparse.Namespace) -> int:
    dest = Path(args.dir).expanduser() if args.dir else paths.assets_dir() / "skills"
    try:
        created = new_skill(dest, args.name, args.description)
    except (BuildError, FileExistsError, ValueError) as exc:
        print(bad(str(exc)))
        return 1
    print(f"{ok('created')} {created}")
    print()
    print("Next: edit body.md and steps/, then run `plumb build`.")
    return 0


# -- parser --------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="plumb",
        description="Evidence-first workflows, quality gates, and skill tooling for Claude Code.",
    )
    parser.add_argument("--version", action="version", version=f"plumb {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    def _shared(p: argparse.ArgumentParser) -> None:
        p.add_argument(
            "--config-dir",
            help="Claude config directory (default: $CLAUDE_CONFIG_DIR, else ~/.claude)",
        )

    p_install = sub.add_parser("install", help="install skills, rules, agents and hooks")
    p_install.add_argument("--dry-run", action="store_true", help="show what would change")
    _shared(p_install)
    p_install.set_defaults(func=cmd_install)

    p_uninstall = sub.add_parser("uninstall", help="remove exactly what Plumb installed")
    p_uninstall.add_argument("--dry-run", action="store_true")
    p_uninstall.add_argument("--force", action="store_true", help="also remove files you edited")
    _shared(p_uninstall)
    p_uninstall.set_defaults(func=cmd_uninstall)

    p_status = sub.add_parser("status", help="what is installed and whether it drifted")
    _shared(p_status)
    p_status.set_defaults(func=cmd_status)

    p_doctor = sub.add_parser("doctor", help="diagnose the environment and the install")
    _shared(p_doctor)
    p_doctor.set_defaults(func=cmd_doctor)

    p_build = sub.add_parser("build", help="compile skill fragments into SKILL.md")
    p_build.add_argument("skill", nargs="*", help="skill directories (default: all shipped skills)")
    p_build.add_argument("--out", help="write SKILL.md files into this directory")
    p_build.set_defaults(func=cmd_build)

    p_new = sub.add_parser("new", help="scaffold a new fragment-authored skill")
    p_new.add_argument("name", help="kebab-case skill name")
    p_new.add_argument("--description", default="", help="frontmatter description")
    p_new.add_argument("--dir", help="where to create it (default: Plumb's own skills dir)")
    p_new.set_defaults(func=cmd_new)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args) or 0)
    except (ValueError, BuildError, SettingsError) as exc:
        # These three all carry a message written for the person reading it.
        # Letting one escape replaces that message with a stack trace, which is
        # strictly less useful than the exception was designed to be.
        #
        # Flush first: stderr is unbuffered and stdout is not, so without this the
        # error surfaces above the output it refers to.
        sys.stdout.flush()
        print(bad(f"error: {exc}"), file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print()
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
