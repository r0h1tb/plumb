"""Hook behaviour.

Hooks ship as standalone scripts run by Claude Code, so these tests import them
the same way the scripts import each other — by putting the hooks directory on
``sys.path``.

The properties under test are the ones that make hooks tolerable rather than
annoying: they stay quiet when they have nothing to say, they never fire twice
for the same thing, and they never raise.
"""

from __future__ import annotations

import importlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

HOOKS = Path(__file__).resolve().parents[1] / "src" / "plumb" / "assets" / "hooks"
sys.path.insert(0, str(HOOKS))

quality_gate = importlib.import_module("quality_gate")
test_first = importlib.import_module("test_first")
stop_guard = importlib.import_module("stop_guard")
session_context = importlib.import_module("session_context")
state = importlib.import_module("_lib.state")
io_lib = importlib.import_module("_lib.io")


@pytest.fixture(autouse=True)
def isolated_markers(tmp_path, monkeypatch):
    """Point marker files at a temp dir so tests never see each other's state."""
    monkeypatch.setattr(state.tempfile, "gettempdir", lambda: str(tmp_path / "markers"))
    (tmp_path / "markers").mkdir(parents=True, exist_ok=True)


def event(**kwargs):
    return kwargs


def write_event(path, session="s1"):
    return {"tool_input": {"file_path": str(path)}, "session_id": session}


class TestState:
    def test_key_is_stable_across_processes(self):
        # The bug this module exists to prevent: builtin hash() is per-process
        # randomised, so a marker keyed on it never matches on the next call.
        code = (
            f"import sys; sys.path.insert(0, {str(HOOKS)!r}); "
            "from _lib.state import marker_path; print(marker_path('k', 'a', 'b'))"
        )
        runs = {
            subprocess.run(
                [sys.executable, "-c", code], capture_output=True, text=True, check=True
            ).stdout.strip()
            for _ in range(3)
        }
        assert len(runs) == 1, "marker path differs between processes"

    def test_seen_is_false_once_then_true(self):
        assert state.seen("k", "a") is False
        assert state.seen("k", "a") is True

    def test_seen_distinguishes_different_keys(self):
        assert state.seen("k", "a") is False
        assert state.seen("k", "b") is False

    def test_recent_is_false_first_then_true_inside_the_window(self):
        assert state.recent("k", "a", window=60) is False
        assert state.recent("k", "a", window=60) is True

    def test_recent_is_false_outside_the_window(self):
        state.recent("k", "a", window=60)
        assert state.recent("k", "a", window=0) is False


class TestIo:
    def test_run_swallows_a_raising_handler(self, capsys):
        def boom(_event):
            raise RuntimeError("kaboom")

        io_lib.run(boom)  # must not propagate
        assert capsys.readouterr().out == ""

    def test_run_emits_nothing_when_handler_returns_none(self, capsys):
        io_lib.run(lambda _e: None)
        assert capsys.readouterr().out == ""

    def test_context_shape_matches_the_hook_protocol(self):
        payload = io_lib.context("PostToolUse", "hi")
        assert payload["hookSpecificOutput"]["hookEventName"] == "PostToolUse"
        assert payload["hookSpecificOutput"]["additionalContext"] == "hi"


class TestQualityGate:
    def test_silent_on_a_clean_short_file(self, tmp_path):
        path = tmp_path / "ok.py"
        path.write_text("x = 1\n")
        assert quality_gate.handler(write_event(path)) is None

    def test_flags_a_very_long_file(self, tmp_path):
        path = tmp_path / "long.py"
        path.write_text("x = 1\n" * 700)
        result = quality_gate.handler(write_event(path))
        assert result is not None
        assert "700 lines" in result["hookSpecificOutput"]["additionalContext"]

    def test_never_blocks(self, tmp_path):
        path = tmp_path / "long.py"
        path.write_text("x = 1\n" * 700)
        result = quality_gate.handler(write_event(path))
        assert "decision" not in result

    @pytest.mark.parametrize(
        "rel",
        ["node_modules/pkg/a.py", ".venv/lib/b.py", "dist/c.js", "build/d.go", "vendor/e.py"],
    )
    def test_skips_generated_and_vendored_trees(self, tmp_path, rel):
        path = tmp_path / rel
        path.parent.mkdir(parents=True)
        path.write_text("x = 1\n" * 700)
        assert quality_gate.handler(write_event(path)) is None

    def test_skips_minified_and_lockfiles(self, tmp_path):
        for name in ("bundle.min.js", "poetry.lock", "app.js.map"):
            path = tmp_path / name
            path.write_text("x\n" * 700)
            assert quality_gate.handler(write_event(path)) is None

    def test_missing_file_is_not_an_error(self, tmp_path):
        assert quality_gate.handler(write_event(tmp_path / "gone.py")) is None

    def test_empty_event_is_not_an_error(self):
        assert quality_gate.handler({}) is None


class TestTestFirst:
    def source_without_test(self, tmp_path):
        (tmp_path / ".git").mkdir()
        path = tmp_path / "service.py"
        path.write_text("def go(): ...\n")
        return path

    def test_nudges_when_no_test_exists(self, tmp_path):
        path = self.source_without_test(tmp_path)
        result = test_first.handler(write_event(path))
        assert result is not None
        assert "No test file exists" in result["hookSpecificOutput"]["additionalContext"]

    def test_only_nudges_once_per_file_per_session(self, tmp_path):
        path = self.source_without_test(tmp_path)
        assert test_first.handler(write_event(path)) is not None
        assert test_first.handler(write_event(path)) is None

    def test_nudges_again_in_a_different_session(self, tmp_path):
        path = self.source_without_test(tmp_path)
        assert test_first.handler(write_event(path, session="a")) is not None
        assert test_first.handler(write_event(path, session="b")) is not None

    @pytest.mark.parametrize("test_name", ["test_service.py", "service_test.py"])
    def test_silent_when_a_sibling_test_exists(self, tmp_path, test_name):
        path = self.source_without_test(tmp_path)
        (tmp_path / test_name).write_text("def test_go(): ...\n")
        assert test_first.handler(write_event(path)) is None

    def test_silent_when_the_test_lives_in_a_tests_tree(self, tmp_path):
        path = self.source_without_test(tmp_path)
        (tmp_path / "tests").mkdir()
        (tmp_path / "tests" / "test_service.py").write_text("def test_go(): ...\n")
        assert test_first.handler(write_event(path)) is None

    @pytest.mark.parametrize("name", ["test_thing.py", "thing_test.go", "thing.test.ts", "thing.spec.ts"])
    def test_never_nudges_about_a_test_file(self, tmp_path, name):
        (tmp_path / ".git").mkdir()
        path = tmp_path / name
        path.write_text("x\n")
        assert test_first.handler(write_event(path)) is None

    @pytest.mark.parametrize("stem", ["__init__", "conftest", "types", "constants"])
    def test_skips_files_that_conventionally_have_no_test(self, tmp_path, stem):
        (tmp_path / ".git").mkdir()
        path = tmp_path / f"{stem}.py"
        path.write_text("x = 1\n")
        assert test_first.handler(write_event(path)) is None

    def test_ignores_languages_with_no_convention(self, tmp_path):
        (tmp_path / ".git").mkdir()
        path = tmp_path / "main.rs"
        path.write_text("fn main() {}\n")
        assert test_first.handler(write_event(path)) is None


class TestStopGuard:
    def buildout(self, tmp_path, status="IN PROGRESS"):
        directory = tmp_path / "docs" / "builds"
        directory.mkdir(parents=True)
        path = directory / "2026-08-15-demo.md"
        path.write_text(f"# Demo\n\n- **Status:** {status}\n\n- [ ] T1 — do it\n")
        return path

    def test_holds_an_in_progress_run(self, tmp_path):
        self.buildout(tmp_path)
        result = stop_guard.handler(event(session_id="s", cwd=str(tmp_path)))
        assert result["decision"] == "block"
        assert "IN PROGRESS" in result["reason"]

    def test_mentions_the_escape_hatch_in_the_message(self, tmp_path):
        self.buildout(tmp_path)
        result = stop_guard.handler(event(session_id="s", cwd=str(tmp_path)))
        assert "Stopping again" in result["reason"]

    def test_second_stop_within_the_window_always_wins(self, tmp_path):
        self.buildout(tmp_path)
        assert stop_guard.handler(event(session_id="s", cwd=str(tmp_path))) is not None
        assert stop_guard.handler(event(session_id="s", cwd=str(tmp_path))) is None

    def test_pending_approval_gets_its_own_message(self, tmp_path):
        directory = tmp_path / "docs" / "plans"
        directory.mkdir(parents=True)
        (directory / "p.md").write_text("- **Status:** PENDING APPROVAL\n")
        result = stop_guard.handler(event(session_id="s", cwd=str(tmp_path)))
        assert "approval gate" in result["reason"]

    def test_silent_when_the_run_is_finished(self, tmp_path):
        self.buildout(tmp_path, status="VERIFIED")
        assert stop_guard.handler(event(session_id="s", cwd=str(tmp_path))) is None

    def test_silent_when_there_is_no_artefact(self, tmp_path):
        assert stop_guard.handler(event(session_id="s", cwd=str(tmp_path))) is None

    def test_ignores_a_stale_artefact(self, tmp_path):
        import os
        import time

        path = self.buildout(tmp_path)
        old = time.time() - (stop_guard.STALE_AFTER_SECONDS + 60)
        os.utime(path, (old, old))
        assert stop_guard.handler(event(session_id="s", cwd=str(tmp_path))) is None


class TestSessionContext:
    def test_points_at_an_open_run_and_lists_open_tasks(self, tmp_path):
        directory = tmp_path / "docs" / "builds"
        directory.mkdir(parents=True)
        (directory / "b.md").write_text(
            "# Demo\n\n- **Status:** IN PROGRESS\n\n- [ ] T1 — index\n- [x] T2 — done\n"
        )
        result = session_context.handler(event(cwd=str(tmp_path)))
        text = result["hookSpecificOutput"]["additionalContext"]
        assert "IN PROGRESS" in text
        assert "T1 — index" in text
        assert "T2" not in text

    def test_silent_with_no_artefacts(self, tmp_path):
        assert session_context.handler(event(cwd=str(tmp_path))) is None

    def test_silent_when_everything_is_finished(self, tmp_path):
        directory = tmp_path / "docs" / "plans"
        directory.mkdir(parents=True)
        (directory / "p.md").write_text("- **Status:** VERIFIED\n")
        assert session_context.handler(event(cwd=str(tmp_path))) is None


class TestScriptsAreExecutable:
    """Every hook must survive being run with an empty or malformed payload."""

    @pytest.mark.parametrize(
        "script", ["quality_gate.py", "test_first.py", "stop_guard.py", "session_context.py"]
    )
    @pytest.mark.parametrize("payload", ["", "{}", "not json", '{"tool_input": null}'])
    def test_runs_cleanly_on_junk_input(self, script, payload):
        proc = subprocess.run(
            [sys.executable, str(HOOKS / script)],
            input=payload,
            capture_output=True,
            text=True,
            timeout=20,
        )
        assert proc.returncode == 0, proc.stderr
        if proc.stdout.strip():
            json.loads(proc.stdout)  # must be valid JSON if anything is emitted
