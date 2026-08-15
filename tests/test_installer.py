"""The guarantees Plumb makes about your config directory.

If any test in this file fails, Plumb is not safe to install.
"""

from __future__ import annotations

import json
from pathlib import Path

from plumb import installer, paths
from plumb.installer import replace_block, strip_block
from plumb.manifest import InstallManifest, classify
from plumb.settings import (
    HOOK_MARKER,
    install_hooks,
    load,
    merge,
    prune,
    remove_hooks,
)
from plumb.settings import dump as dump_settings


class TestMerge:
    def test_adds_missing_keys(self):
        merged, added, skipped = merge({}, {"a": 1})
        assert merged == {"a": 1}
        assert added == [["a"]]
        assert skipped == []

    def test_never_overwrites_an_existing_value(self):
        # The central promise: your settings are yours.
        merged, added, skipped = merge({"a": "mine"}, {"a": "theirs"})
        assert merged["a"] == "mine"
        assert added == []
        assert skipped == [["a"]]

    def test_recurses_into_nested_objects(self):
        merged, added, _ = merge({"env": {"A": "1"}}, {"env": {"B": "2"}})
        assert merged["env"] == {"A": "1", "B": "2"}
        assert added == [["env", "B"]]

    def test_nested_conflict_keeps_the_users_value(self):
        merged, _, skipped = merge(
            {"permissions": {"defaultMode": "acceptEdits"}},
            {"permissions": {"defaultMode": "bypassPermissions"}},
        )
        assert merged["permissions"]["defaultMode"] == "acceptEdits"
        assert skipped == [["permissions", "defaultMode"]]

    def test_identical_values_are_neither_added_nor_skipped(self):
        _, added, skipped = merge({"a": 1}, {"a": 1})
        assert added == [] and skipped == []

    def test_does_not_mutate_its_input(self):
        original = {"env": {"A": "1"}}
        merge(original, {"env": {"B": "2"}})
        assert original == {"env": {"A": "1"}}


class TestPrune:
    def test_removes_the_named_key(self):
        assert prune({"a": 1, "b": 2}, [["a"]]) == {"b": 2}

    def test_removes_nested_keys(self):
        assert prune({"env": {"A": "1", "B": "2"}}, [["env", "A"]]) == {"env": {"B": "2"}}

    def test_drops_containers_that_become_empty(self):
        assert prune({"env": {"A": "1"}}, [["env", "A"]]) == {}

    def test_keeps_containers_that_still_hold_user_data(self):
        assert prune({"env": {"A": "1", "MINE": "x"}}, [["env", "A"]]) == {"env": {"MINE": "x"}}

    def test_missing_key_is_not_an_error(self):
        assert prune({"a": 1}, [["nope", "deep"]]) == {"a": 1}


class TestHooks:
    def spec(self, name="quality_gate.py"):
        return {
            "PostToolUse": [
                {
                    "matcher": "Write|Edit",
                    "hooks": [{"type": "command", "command": f"python3 /x/{HOOK_MARKER}{name}"}],
                }
            ]
        }

    def test_installs_into_an_empty_settings_file(self):
        result = install_hooks({}, self.spec())
        assert len(result["hooks"]["PostToolUse"]) == 1

    def test_reinstalling_does_not_stack_duplicates(self):
        once = install_hooks({}, self.spec())
        twice = install_hooks(once, self.spec())
        assert len(twice["hooks"]["PostToolUse"]) == 1

    def test_preserves_user_hooks_in_the_same_event(self):
        user = {
            "hooks": {
                "PostToolUse": [{"matcher": "Write", "hooks": [{"type": "command", "command": "my-own.sh"}]}]
            }
        }
        result = install_hooks(user, self.spec())
        commands = [h["command"] for g in result["hooks"]["PostToolUse"] for h in g["hooks"]]
        assert "my-own.sh" in commands
        assert len(result["hooks"]["PostToolUse"]) == 2

    def test_user_hooks_stay_first(self):
        user = {"hooks": {"PostToolUse": [{"hooks": [{"type": "command", "command": "mine.sh"}]}]}}
        result = install_hooks(user, self.spec())
        assert result["hooks"]["PostToolUse"][0]["hooks"][0]["command"] == "mine.sh"

    def test_remove_strips_only_plumb_groups(self):
        user = {"hooks": {"PostToolUse": [{"hooks": [{"type": "command", "command": "mine.sh"}]}]}}
        installed = install_hooks(user, self.spec())
        cleaned, removed = remove_hooks(installed)
        assert removed == 1
        commands = [h["command"] for g in cleaned["hooks"]["PostToolUse"] for h in g["hooks"]]
        assert commands == ["mine.sh"]

    def test_remove_drops_the_hooks_key_when_nothing_is_left(self):
        cleaned, _ = remove_hooks(install_hooks({}, self.spec()))
        assert "hooks" not in cleaned

    def test_remove_on_untouched_settings_is_a_no_op(self):
        cleaned, removed = remove_hooks({"other": 1})
        assert removed == 0 and cleaned == {"other": 1}


class TestMemoryBlock:
    def test_inserts_into_an_empty_document(self):
        result = replace_block("", "INDEX")
        assert paths.BLOCK_BEGIN in result and "INDEX" in result

    def test_appends_without_disturbing_user_prose(self):
        result = replace_block("# My notes\n\nDon't touch this.\n", "INDEX")
        assert "# My notes" in result
        assert "Don't touch this." in result
        assert result.index("My notes") < result.index(paths.BLOCK_BEGIN)

    def test_replaces_a_previous_block_in_place(self):
        first = replace_block("# Mine\n", "OLD")
        second = replace_block(first, "NEW")
        assert "NEW" in second
        assert "OLD" not in second
        assert second.count(paths.BLOCK_BEGIN) == 1

    def test_preserves_text_written_after_the_block(self):
        doc = replace_block("# Head\n", "INDEX") + "\n## My own section\n\nkeep me\n"
        result = replace_block(doc, "UPDATED")
        assert "keep me" in result
        assert "# Head" in result
        assert "UPDATED" in result

    def test_strip_removes_only_the_block(self):
        doc = replace_block("# Mine\n\nprose\n", "INDEX")
        stripped = strip_block(doc)
        assert "INDEX" not in stripped
        assert "# Mine" in stripped and "prose" in stripped

    def test_strip_is_a_no_op_when_no_block_exists(self):
        assert strip_block("# Just mine\n") == "# Just mine\n"

    def test_round_trip_leaves_the_document_equivalent(self):
        original = "# Notes\n\nSome prose.\n"
        assert strip_block(replace_block(original, "INDEX")).strip() == original.strip()


class TestInstallRoundTrip:
    def test_install_creates_skills_rules_agents_and_hooks(self, tmp_path):
        installer.install(tmp_path)
        assert (tmp_path / "skills" / "land" / "SKILL.md").is_file()
        assert (tmp_path / "skills" / "fix" / "SKILL.md").is_file()
        assert (tmp_path / "plumb" / "rules" / "evidence.md").is_file()
        assert (tmp_path / "agents" / "plumb-diff-review.md").is_file()
        assert (tmp_path / "plumb" / "hooks" / "quality_gate.py").is_file()
        assert (tmp_path / "plumb" / "hooks" / "_lib" / "io.py").is_file()

    def test_install_writes_a_manifest_covering_every_file(self, tmp_path):
        installer.install(tmp_path)
        manifest = InstallManifest.load(tmp_path)
        assert manifest is not None
        assert all(s.status == "clean" for s in classify(manifest, tmp_path))

    def test_dry_run_writes_nothing(self, tmp_path):
        report = installer.install(tmp_path, dry_run=True)
        assert report.actions
        assert not any(tmp_path.iterdir())

    def test_install_is_idempotent(self, tmp_path):
        installer.install(tmp_path)
        first = (tmp_path / "skills" / "land" / "SKILL.md").read_text()
        settings_first = load(paths.settings_path(tmp_path))

        installer.install(tmp_path)
        assert (tmp_path / "skills" / "land" / "SKILL.md").read_text() == first
        assert load(paths.settings_path(tmp_path)) == settings_first

    def test_install_registers_hooks_pointing_at_the_installed_path(self, tmp_path):
        installer.install(tmp_path)
        settings = load(paths.settings_path(tmp_path))
        commands = [h["command"] for groups in settings["hooks"].values() for g in groups for h in g["hooks"]]
        assert commands, "no hooks registered"
        assert all(str(tmp_path) in c for c in commands)

    def test_install_never_sets_bypass_permissions(self, tmp_path):
        # Non-negotiable. Plumb does not weaken your permission posture.
        installer.install(tmp_path)
        settings = load(paths.settings_path(tmp_path))
        assert settings.get("permissions", {}).get("defaultMode") != "bypassPermissions"
        assert "bypassPermissions" not in json.dumps(settings)

    def test_install_preserves_unrelated_user_settings(self, tmp_path):
        dump_settings(paths.settings_path(tmp_path), {"model": "opus", "env": {"MINE": "1"}})
        installer.install(tmp_path)
        settings = load(paths.settings_path(tmp_path))
        assert settings["model"] == "opus"
        assert settings["env"]["MINE"] == "1"

    def test_uninstall_removes_everything_it_installed(self, tmp_path):
        installer.install(tmp_path)
        installer.uninstall(tmp_path)
        assert not (tmp_path / "skills" / "land").exists()
        assert not (tmp_path / "plumb").exists()
        assert not (tmp_path / ".plumb-manifest.json").exists()

    def test_uninstall_keeps_files_you_edited(self, tmp_path):
        # The guarantee that makes installing into $HOME defensible.
        installer.install(tmp_path)
        edited = tmp_path / "plumb" / "rules" / "evidence.md"
        edited.write_text("# My own version\n")

        report = installer.uninstall(tmp_path)
        assert edited.is_file()
        assert edited.read_text() == "# My own version\n"
        assert any("evidence.md" in k for k in report.kept)

    def test_uninstall_force_removes_edited_files_too(self, tmp_path):
        installer.install(tmp_path)
        edited = tmp_path / "plumb" / "rules" / "evidence.md"
        edited.write_text("# Mine\n")
        installer.uninstall(tmp_path, force=True)
        assert not edited.exists()

    def test_uninstall_restores_settings_to_what_the_user_had(self, tmp_path):
        before = {"model": "opus", "env": {"MINE": "1"}}
        dump_settings(paths.settings_path(tmp_path), before)
        installer.install(tmp_path)
        installer.uninstall(tmp_path)
        assert load(paths.settings_path(tmp_path)) == before

    def test_uninstall_preserves_user_memory_prose(self, tmp_path):
        memory = paths.memory_path(tmp_path)
        memory.write_text("# My memory\n\nImportant note.\n")
        installer.install(tmp_path)
        installer.uninstall(tmp_path)
        text = memory.read_text()
        assert "Important note." in text
        assert paths.BLOCK_BEGIN not in text

    def test_uninstall_without_a_manifest_does_nothing(self, tmp_path):
        (tmp_path / "skills").mkdir()
        (tmp_path / "skills" / "not-ours.md").write_text("mine")
        report = installer.uninstall(tmp_path)
        assert report.warnings
        assert (tmp_path / "skills" / "not-ours.md").is_file()

    def test_reinstall_then_uninstall_still_removes_settings_keys(self, tmp_path):
        # Regression: on a re-install the fragment's keys already hold our values,
        # so merge() reports them as neither added nor conflicting. Without
        # carrying ownership forward, the second manifest forgot them and
        # uninstall left PLUMB_INSTALLED behind.
        installer.install(tmp_path)
        installer.install(tmp_path)
        installer.uninstall(tmp_path)
        assert load(paths.settings_path(tmp_path)) == {}

    def test_uninstall_clears_pycache_left_by_the_hooks(self, tmp_path):
        # Regression: hooks import each other at runtime, so CPython writes
        # __pycache__ into the installed tree. A non-empty dir survived pruning.
        installer.install(tmp_path)
        cache = tmp_path / "plumb" / "hooks" / "_lib" / "__pycache__"
        cache.mkdir(parents=True, exist_ok=True)
        (cache / "io.cpython-312.pyc").write_bytes(b"\x00")

        installer.uninstall(tmp_path)
        assert not (tmp_path / "plumb").exists()

    def test_full_cycle_leaves_no_trace(self, tmp_path):
        installer.install(tmp_path)
        installer.uninstall(tmp_path)
        leftovers = [p for p in tmp_path.rglob("*") if p.is_file()]
        # settings.json may remain, but must be empty of Plumb content.
        assert all(p.name == "settings.json" for p in leftovers), leftovers
        assert load(paths.settings_path(tmp_path)) == {}


class TestDoctor:
    def test_reports_when_not_installed(self, tmp_path):
        report = installer.doctor(tmp_path)
        assert any("not installed" in w for w in report.warnings)

    def test_flags_bypass_permissions_set_by_something_else(self, tmp_path):
        installer.install(tmp_path)
        settings = load(paths.settings_path(tmp_path))
        settings["permissions"] = {"defaultMode": "bypassPermissions"}
        dump_settings(paths.settings_path(tmp_path), settings)

        report = installer.doctor(tmp_path)
        assert any("bypassPermissions" in w for w in report.warnings)

    def test_detects_a_file_you_edited(self, tmp_path):
        installer.install(tmp_path)
        (tmp_path / "plumb" / "rules" / "evidence.md").write_text("changed")
        report = installer.doctor(tmp_path)
        assert any("evidence.md" in k for k in report.kept)

    def test_detects_a_missing_file(self, tmp_path):
        installer.install(tmp_path)
        (tmp_path / "skills" / "land" / "SKILL.md").unlink()
        report = installer.doctor(tmp_path)
        assert any("SKILL.md" in w for w in report.warnings)


class TestRuleIndexPaths:
    """The index must point at where the rules actually landed.

    Regression: the paths were hardcoded to `~/.claude/plumb/rules/...`. Under
    CLAUDE_CONFIG_DIR that is a directory the rules are not in, so every lookup
    Claude makes from the index fails — silently, because a rule that cannot be
    read just does not influence anything.
    """

    def test_custom_config_dir_is_reflected_in_the_index(self, tmp_path):
        installer.install(tmp_path)
        index = paths.memory_path(tmp_path).read_text()
        assert str(tmp_path) in index
        assert "~/.claude/plumb/rules" not in index

    def test_every_path_in_the_index_exists_on_disk(self, tmp_path):
        import re

        installer.install(tmp_path)
        index = paths.memory_path(tmp_path).read_text()
        referenced = re.findall(r"`([^`]*plumb/rules/[^`]+)`", index)
        assert referenced, "index lists no rules"
        for ref in referenced:
            assert Path(ref.replace("~", str(Path.home()))).is_file(), f"{ref} does not exist"

    def test_default_config_dir_still_renders_as_a_tilde_path(self, monkeypatch, tmp_path):
        # A literal home path would leak the username into a file people commit.
        monkeypatch.setattr(Path, "home", classmethod(lambda _cls: tmp_path))
        installer.install(tmp_path / ".claude")
        index = (tmp_path / ".claude" / "CLAUDE.md").read_text()
        assert "~/.claude/plumb/rules/evidence.md" in index
