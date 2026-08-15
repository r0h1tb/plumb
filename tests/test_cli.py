"""CLI, scaffolding, and config-directory resolution.

``paths.claude_config_dir`` gets the most attention here. It decides which
directory Plumb is about to write into, and it is documented as *failing closed*
on a malformed ``CLAUDE_CONFIG_DIR`` — because silently falling back to
``~/.claude`` would target the user's personal profile at exactly the moment they
were trying to point somewhere else. That is a safety property, so it is tested
like one.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from plumb import paths
from plumb.cli import main
from plumb.compiler import BuildError, compile_skill
from plumb.scaffold import new_skill


class TestConfigDirResolution:
    def test_defaults_to_dot_claude_in_home(self, monkeypatch):
        monkeypatch.delenv("CLAUDE_CONFIG_DIR", raising=False)
        assert paths.claude_config_dir() == Path.home() / ".claude"

    def test_honours_an_absolute_override(self, monkeypatch, tmp_path):
        monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path))
        assert paths.claude_config_dir() == tmp_path

    def test_expands_a_tilde(self, monkeypatch):
        monkeypatch.setenv("CLAUDE_CONFIG_DIR", "~/somewhere")
        assert paths.claude_config_dir() == Path.home() / "somewhere"

    @pytest.mark.parametrize("value", ["", "   ", "\t"])
    def test_refuses_an_empty_override(self, monkeypatch, value):
        # Falling back to ~/.claude here would write into the user's personal
        # profile precisely when they were trying to avoid it.
        monkeypatch.setenv("CLAUDE_CONFIG_DIR", value)
        with pytest.raises(ValueError, match="empty"):
            paths.claude_config_dir()

    @pytest.mark.parametrize("value", ["relative/path", "./here", "../up"])
    def test_refuses_a_relative_override(self, monkeypatch, value):
        monkeypatch.setenv("CLAUDE_CONFIG_DIR", value)
        with pytest.raises(ValueError, match="absolute"):
            paths.claude_config_dir()

    def test_assets_dir_exists(self):
        assert paths.assets_dir().is_dir()


class TestScaffold:
    def test_creates_a_skill_that_compiles_immediately(self, tmp_path):
        # A scaffold that fails its own build teaches the wrong thing on contact.
        skill_dir = new_skill(tmp_path, "demo-skill")
        compiled = compile_skill(skill_dir)
        assert not compiled.errors, [f.message for f in compiled.errors]

    def test_creates_the_expected_layout(self, tmp_path):
        skill_dir = new_skill(tmp_path, "demo-skill")
        assert (skill_dir / "skill.json").is_file()
        assert (skill_dir / "body.md").is_file()
        assert (skill_dir / "steps" / "01-first.md").is_file()

    def test_uses_the_given_description(self, tmp_path):
        skill_dir = new_skill(tmp_path, "demo-skill", "Does a thing. Use when asked.")
        manifest = json.loads((skill_dir / "skill.json").read_text())
        assert manifest["description"] == "Does a thing. Use when asked."

    @pytest.mark.parametrize("bad", ["Demo", "demo skill", "demo!", "1demo", ""])
    def test_rejects_a_name_that_cannot_be_a_command(self, tmp_path, bad):
        with pytest.raises(ValueError, match="kebab-case"):
            new_skill(tmp_path, bad)

    def test_refuses_to_overwrite_an_existing_skill(self, tmp_path):
        new_skill(tmp_path, "demo-skill")
        with pytest.raises(FileExistsError):
            new_skill(tmp_path, "demo-skill")


class TestCli:
    def test_version_exits_zero(self, capsys):
        with pytest.raises(SystemExit) as exc:
            main(["--version"])
        assert exc.value.code == 0
        assert "plumb" in capsys.readouterr().out

    def test_no_subcommand_is_an_error(self):
        with pytest.raises(SystemExit) as exc:
            main([])
        assert exc.value.code != 0

    def test_install_then_status_then_uninstall(self, tmp_path, capsys):
        assert main(["install", "--config-dir", str(tmp_path)]) == 0
        assert main(["status", "--config-dir", str(tmp_path)]) == 0
        assert main(["uninstall", "--config-dir", str(tmp_path)]) == 0
        assert "installed" in capsys.readouterr().out

    def test_dry_run_writes_nothing(self, tmp_path, capsys):
        assert main(["install", "--dry-run", "--config-dir", str(tmp_path)]) == 0
        assert list(tmp_path.iterdir()) == []
        assert "dry run" in capsys.readouterr().out

    def test_status_is_nonzero_when_not_installed(self, tmp_path, capsys):
        assert main(["status", "--config-dir", str(tmp_path)]) == 1
        assert "not installed" in capsys.readouterr().out

    def test_status_reports_a_file_you_edited(self, tmp_path, capsys):
        main(["install", "--config-dir", str(tmp_path)])
        (tmp_path / "plumb" / "rules" / "evidence.md").write_text("mine\n")
        main(["status", "--config-dir", str(tmp_path)])
        assert "edited" in capsys.readouterr().out

    def test_doctor_warns_when_not_installed(self, tmp_path, capsys):
        assert main(["doctor", "--config-dir", str(tmp_path)]) == 1
        assert "not installed" in capsys.readouterr().out

    def test_doctor_is_clean_after_install(self, tmp_path, capsys, monkeypatch):
        monkeypatch.setattr("plumb.installer.shutil.which", lambda _name: "/usr/bin/claude")
        main(["install", "--config-dir", str(tmp_path)])
        assert main(["doctor", "--config-dir", str(tmp_path)]) == 0
        assert "match the manifest" in capsys.readouterr().out

    def test_uninstall_reports_files_it_kept(self, tmp_path, capsys):
        main(["install", "--config-dir", str(tmp_path)])
        (tmp_path / "plumb" / "rules" / "evidence.md").write_text("mine\n")
        main(["uninstall", "--config-dir", str(tmp_path)])
        assert "Files you edited were left in place" in capsys.readouterr().out

    def test_build_compiles_the_shipped_skills(self, capsys):
        assert main(["build"]) == 0
        assert "land" in capsys.readouterr().out

    def test_build_writes_to_an_output_directory(self, tmp_path, capsys):
        assert main(["build", "--out", str(tmp_path)]) == 0
        assert (tmp_path / "land" / "SKILL.md").is_file()
        assert "wrote" in capsys.readouterr().out

    def test_build_fails_on_a_broken_skill(self, tmp_path, capsys):
        broken = tmp_path / "broken"
        broken.mkdir()
        (broken / "skill.json").write_text("{ not json")
        assert main(["build", str(broken)]) == 1
        assert "FAIL" in capsys.readouterr().out

    def test_new_scaffolds_into_a_chosen_directory(self, tmp_path, capsys):
        assert main(["new", "my-skill", "--dir", str(tmp_path)]) == 0
        assert (tmp_path / "my-skill" / "skill.json").is_file()
        assert "created" in capsys.readouterr().out

    def test_new_reports_a_bad_name_without_traceback(self, tmp_path, capsys):
        assert main(["new", "Bad Name", "--dir", str(tmp_path)]) == 1
        assert "kebab-case" in capsys.readouterr().out

    def test_a_bad_config_dir_is_a_clean_error(self, monkeypatch, capsys):
        monkeypatch.setenv("CLAUDE_CONFIG_DIR", "relative/nope")
        assert main(["status"]) == 2
        assert "absolute" in capsys.readouterr().err

    def test_keyboard_interrupt_exits_130(self, monkeypatch):
        def interrupt(_args):
            raise KeyboardInterrupt

        monkeypatch.setattr("plumb.cli.cmd_status", interrupt)
        assert main(["status", "--config-dir", "/tmp"]) == 130

    def test_build_error_is_reported_not_raised(self, monkeypatch, capsys):
        def boom(_args):
            raise BuildError("something went wrong")

        monkeypatch.setattr("plumb.cli.cmd_build", boom)
        assert main(["build"]) == 2
        assert "something went wrong" in capsys.readouterr().err


class TestCorruptSettings:
    """A settings.json Plumb cannot parse must produce a clean error.

    Regression: SettingsError inherits from Exception, not ValueError, so it
    escaped `main`'s except clause. The message it carries is deliberately
    actionable — telling the user to fix or move the file — and they were seeing
    it wrapped in a stack trace instead.
    """

    @pytest.fixture
    def corrupt(self, tmp_path):
        (tmp_path / "settings.json").write_text("{ this is not valid json\n")
        return tmp_path

    def test_install_reports_it_cleanly(self, corrupt, capsys):
        code = main(["install", "--config-dir", str(corrupt)])
        assert code == 2, "should be the clean-error exit code, not an unhandled crash"
        assert "not valid JSON" in capsys.readouterr().err

    @pytest.mark.parametrize("command", ["uninstall", "doctor"])
    def test_reported_cleanly_when_corrupted_after_install(self, tmp_path, command, capsys):
        # Both only read settings once a manifest exists, so the realistic path
        # is: install cleanly, then the file gets mangled later.
        main(["install", "--config-dir", str(tmp_path)])
        capsys.readouterr()
        (tmp_path / "settings.json").write_text("{ mangled\n")

        code = main([command, "--config-dir", str(tmp_path)])
        assert code == 2
        assert "not valid JSON" in capsys.readouterr().err

    def test_the_actionable_advice_survives(self, corrupt, capsys):
        main(["install", "--config-dir", str(corrupt)])
        assert "fix or move it" in capsys.readouterr().err

    def test_the_corrupt_file_is_never_overwritten(self, corrupt):
        before = (corrupt / "settings.json").read_text()
        main(["install", "--config-dir", str(corrupt)])
        assert (corrupt / "settings.json").read_text() == before
