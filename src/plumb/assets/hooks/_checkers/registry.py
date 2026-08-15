"""Per-language checkers.

A checker is ``(Path) -> str``. It returns a short problem description, or ``""``
when there is nothing to say. Every checker must:

* **detect before running** — no config for that tool, no run;
* **stay fast** — a few seconds at most, it fires on every edit;
* **stay quiet** — say nothing unless there is a finding.

Adding a language means adding one function and one row in :data:`CHECKERS`.
"""

from __future__ import annotations

import sys
from collections.abc import Callable
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from _lib.project import find_up, has_config, have, run, trim  # noqa: E402

# A file past this length is usually several files wearing a trenchcoat. Advisory.
LONG_FILE_LINES = 600


def check_python(path: Path) -> str:
    if not has_config(path, "[tool.ruff]", "pyproject.toml") and not has_config(
        path, "", "ruff.toml", ".ruff.toml"
    ):
        return ""
    if not have("ruff"):
        return ""
    # `concise` gives one line per finding. The default format renders a source
    # excerpt and a fix diff per finding, which is a wall of text in a context
    # window — the agent can open the file itself if it needs to see the code.
    code, out = run(["ruff", "check", "--quiet", "--output-format", "concise", str(path)])
    return f"ruff:\n{trim(out)}" if code != 0 and out.strip() else ""


def check_typescript(path: Path) -> str:
    pkg = find_up(path, "package.json")
    if pkg is None:
        return ""
    root = pkg.parent

    eslint_config = find_up(path, "eslint.config.js", "eslint.config.mjs", ".eslintrc.json", ".eslintrc.cjs")
    if eslint_config is None:
        return ""

    local = root / "node_modules" / ".bin" / "eslint"
    cmd = [str(local)] if local.exists() else (["eslint"] if have("eslint") else [])
    if not cmd:
        return ""

    code, out = run([*cmd, "--format", "compact", str(path)], cwd=root)
    return f"eslint:\n{trim(out)}" if code != 0 and out.strip() else ""


def check_go(path: Path) -> str:
    if find_up(path, "go.mod") is None or not have("gofmt"):
        return ""
    code, out = run(["gofmt", "-l", str(path)])
    if code == 0 and out.strip():
        return "gofmt: file is not formatted — run `gofmt -w` on it"
    return ""


def check_rust(path: Path) -> str:
    if find_up(path, "Cargo.toml") is None or not have("rustfmt"):
        return ""
    code, out = run(["rustfmt", "--check", "--edition", "2021", str(path)])
    return "rustfmt: file is not formatted — run `cargo fmt`" if code != 0 and out.strip() else ""


CHECKERS: dict[str, Callable[[Path], str]] = {
    ".py": check_python,
    ".ts": check_typescript,
    ".tsx": check_typescript,
    ".js": check_typescript,
    ".jsx": check_typescript,
    ".mjs": check_typescript,
    ".go": check_go,
    ".rs": check_rust,
}


def check_length(path: Path) -> str:
    """Advisory note for very long files. Cheap, language-agnostic, often right."""
    try:
        count = sum(1 for _ in path.open("r", encoding="utf-8", errors="replace"))
    except OSError:
        return ""
    if count > LONG_FILE_LINES:
        return (
            f"{path.name} is {count} lines. Not an error — but if this edit added a "
            "second responsibility, splitting it now is cheaper than later."
        )
    return ""


def check(path: Path) -> list[str]:
    """Run every applicable checker. Returns the findings worth reporting."""
    findings: list[str] = []

    checker = CHECKERS.get(path.suffix)
    if checker is not None:
        result = checker(path)
        if result:
            findings.append(result)

    length = check_length(path)
    if length:
        findings.append(length)

    return findings
