"""Language checkers, exercised against the real tools where they exist.

Two behaviours matter for every checker, and both are tested here:

1. **It detects a real problem** when the project has configured that tool.
2. **It stays completely silent** when the project has not.

The second is the one that keeps hook output worth reading. Reporting findings
from a linter a team deliberately does not use is how people learn to ignore
everything a hook says — including the finding that mattered.

Tests skip when the toolchain is absent rather than failing, so a contributor
without Go installed still gets a green suite. CI runners have Go and Node, so
those paths are covered there even when they cannot be covered locally.
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

import pytest

HOOKS = Path(__file__).resolve().parents[1] / "src" / "plumb" / "assets" / "hooks"
sys.path.insert(0, str(HOOKS))

from _checkers import registry
from _lib import project


@pytest.fixture(autouse=True)
def clear_detection_cache():
    """Detection helpers are lru_cached; tmp_path reuse would poison them."""
    project.find_root.cache_clear()
    project.find_up.cache_clear()
    project.has_config.cache_clear()
    yield


def have(tool: str) -> bool:
    return shutil.which(tool) is not None


class TestLengthCheck:
    """Language-agnostic, no external tool, so it always runs."""

    def test_silent_on_a_short_file(self, tmp_path):
        path = tmp_path / "short.py"
        path.write_text("x = 1\n")
        assert registry.check_length(path) == ""

    def test_flags_a_long_file(self, tmp_path):
        path = tmp_path / "long.py"
        path.write_text("x = 1\n" * (registry.LONG_FILE_LINES + 1))
        assert "lines" in registry.check_length(path)

    def test_silent_exactly_at_the_threshold(self, tmp_path):
        path = tmp_path / "edge.py"
        path.write_text("x = 1\n" * registry.LONG_FILE_LINES)
        assert registry.check_length(path) == ""

    def test_unreadable_file_is_not_an_error(self, tmp_path):
        assert registry.check_length(tmp_path / "missing.py") == ""


@pytest.mark.skipif(not have("ruff"), reason="ruff not installed")
class TestPython:
    def test_reports_a_finding_when_ruff_is_configured(self, tmp_path):
        (tmp_path / "pyproject.toml").write_text("[tool.ruff]\nline-length = 88\n")
        path = tmp_path / "bad.py"
        path.write_text("import os\n")
        assert "ruff" in registry.check_python(path)

    def test_silent_when_the_project_does_not_configure_ruff(self, tmp_path):
        # No pyproject [tool.ruff], no ruff.toml — this project chose something else.
        path = tmp_path / "bad.py"
        path.write_text("import os\n")
        assert registry.check_python(path) == ""

    def test_silent_on_clean_code(self, tmp_path):
        (tmp_path / "ruff.toml").write_text("line-length = 88\n")
        path = tmp_path / "ok.py"
        path.write_text('"""Doc."""\n\nX = 1\n')
        assert registry.check_python(path) == ""

    def test_output_is_the_concise_format(self, tmp_path):
        # The default format renders a source excerpt and a fix diff per finding,
        # which is a wall of text in a context window.
        (tmp_path / "ruff.toml").write_text("line-length = 88\n")
        path = tmp_path / "bad.py"
        path.write_text("import os\nimport sys\n")
        out = registry.check_python(path)
        assert "F401" in out
        assert "|" not in out, "looks like ruff's default rendered output"


@pytest.mark.skipif(not have("gofmt"), reason="gofmt not installed")
class TestGo:
    def test_flags_unformatted_code_in_a_module(self, tmp_path):
        (tmp_path / "go.mod").write_text("module example.com/x\n\ngo 1.21\n")
        path = tmp_path / "bad.go"
        path.write_text("package main\nfunc main(){\nx:=1\n_=x\n}\n")
        assert "gofmt" in registry.check_go(path)

    def test_silent_on_formatted_code(self, tmp_path):
        (tmp_path / "go.mod").write_text("module example.com/x\n\ngo 1.21\n")
        path = tmp_path / "ok.go"
        path.write_text("package main\n\nfunc ok() {}\n")
        assert registry.check_go(path) == ""

    def test_silent_outside_a_go_module(self, tmp_path):
        path = tmp_path / "bad.go"
        path.write_text("package main\nfunc main(){\nx:=1\n_=x\n}\n")
        assert registry.check_go(path) == ""


class TestTypescript:
    def test_silent_without_a_package_json(self, tmp_path):
        path = tmp_path / "a.ts"
        path.write_text("const x: any = 1\n")
        assert registry.check_typescript(path) == ""

    def test_silent_without_an_eslint_config(self, tmp_path):
        # package.json alone is not consent to be linted.
        (tmp_path / "package.json").write_text("{}")
        path = tmp_path / "a.ts"
        path.write_text("const x: any = 1\n")
        assert registry.check_typescript(path) == ""


@pytest.mark.skipif(not have("eslint"), reason="eslint not installed")
class TestTypescriptWithRealEslint:
    """Regression: ESLint 9 removed the `compact` formatter from core.

    Asking for it made eslint print an install-this-package error instead of
    findings — on every edit, including on files with nothing wrong. A hook that
    emits noise on clean files is worse than no hook, because it trains people to
    ignore everything hooks say.
    """

    @pytest.fixture
    def project(self, tmp_path):
        (tmp_path / "package.json").write_text('{"name":"t","version":"1.0.0","type":"module"}')
        (tmp_path / "eslint.config.js").write_text(
            'export default [{ rules: { "no-unused-vars": "error", "no-undef": "off" } }];\n'
        )
        return tmp_path

    def test_reports_a_real_finding(self, project):
        path = project / "bad.js"
        path.write_text("const unused = 1;\nexport const ok = 2;\n")
        out = registry.check_typescript(path)
        assert "no-unused-vars" in out
        assert "bad.js:1:" in out

    def test_completely_silent_on_a_clean_file(self, project):
        path = project / "good.js"
        path.write_text("export const ok = 2;\n")
        assert registry.check_typescript(path) == ""

    def test_never_leaks_a_formatter_or_tooling_error(self, project):
        for name, body in [("a.js", "const u = 1;\n"), ("b.js", "export const ok = 1;\n")]:
            path = project / name
            path.write_text(body)
            out = registry.check_typescript(path)
            assert "formatter" not in out.lower()
            assert "npm install" not in out.lower()

    def test_silent_when_the_eslint_config_is_broken(self, tmp_path):
        # A project whose eslint setup is broken has a problem to fix; it is not
        # something to shout about on every keystroke.
        (tmp_path / "package.json").write_text('{"name":"t","version":"1.0.0","type":"module"}')
        (tmp_path / "eslint.config.js").write_text("this is not valid javascript {{{\n")
        path = tmp_path / "a.js"
        path.write_text("const u = 1;\n")
        assert registry.check_typescript(path) == ""


class TestRust:
    def test_silent_outside_a_cargo_project(self, tmp_path):
        path = tmp_path / "a.rs"
        path.write_text("fn main(){}\n")
        assert registry.check_rust(path) == ""


@pytest.mark.skipif(not have("rustfmt"), reason="rustfmt not installed")
class TestRustWithRealRustfmt:
    def test_flags_unformatted_code_in_a_crate(self, tmp_path):
        (tmp_path / "Cargo.toml").write_text('[package]\nname = "t"\nversion = "0.1.0"\n')
        path = tmp_path / "bad.rs"
        path.write_text("fn  main( ){let x=1;let _=x;}\n")
        assert "rustfmt" in registry.check_rust(path)

    def test_silent_on_formatted_code(self, tmp_path):
        (tmp_path / "Cargo.toml").write_text('[package]\nname = "t"\nversion = "0.1.0"\n')
        path = tmp_path / "ok.rs"
        path.write_text("fn main() {\n    let x = 1;\n    let _ = x;\n}\n")
        assert registry.check_rust(path) == ""


class TestDispatch:
    def test_unknown_extension_only_gets_the_length_check(self, tmp_path):
        path = tmp_path / "notes.txt"
        path.write_text("hello\n")
        assert registry.check(path) == []

    def test_unknown_extension_still_gets_flagged_when_huge(self, tmp_path):
        path = tmp_path / "notes.txt"
        path.write_text("line\n" * (registry.LONG_FILE_LINES + 1))
        assert len(registry.check(path)) == 1

    def test_every_registered_extension_has_a_callable(self):
        for suffix, checker in registry.CHECKERS.items():
            assert suffix.startswith("."), suffix
            assert callable(checker)


class TestRunHelper:
    def test_missing_binary_reads_as_a_clean_result(self):
        # A hook that announces "the linter is missing" on every edit is noise.
        code, out = project.run(["definitely-not-a-real-binary-xyz"])
        assert (code, out) == (0, "")

    def test_timeout_reads_as_a_clean_result(self):
        code, out = project.run([sys.executable, "-c", "import time; time.sleep(5)"], timeout=0.2)
        assert (code, out) == (0, "")

    def test_trim_keeps_short_output_whole(self):
        assert project.trim("a\nb\nc") == "a\nb\nc"

    def test_trim_caps_long_output_and_says_how_much_it_hid(self):
        trimmed = project.trim("\n".join(str(i) for i in range(50)), max_lines=5)
        assert trimmed.count("\n") == 5
        assert "45 more line(s)" in trimmed

    def test_trim_drops_blank_lines(self):
        assert project.trim("a\n\n\nb") == "a\nb"
