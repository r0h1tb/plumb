from __future__ import annotations

import json

import pytest

from plumb.compiler import (
    BuildError,
    canonicalize,
    compile_skill,
    digest_of,
    discover,
    write_skill,
)


def make_skill(root, name="demo", **overrides):
    """Write a minimal valid skill and return its directory."""
    skill_dir = root / name
    (skill_dir / "steps").mkdir(parents=True)

    manifest = {
        "schema": 1,
        "name": name,
        "description": "Does the demo thing end to end. Use when the user types /demo.",
        "steps": [{"id": "01", "file": "steps/01.md"}],
    }
    manifest.update(overrides)

    (skill_dir / "skill.json").write_text(json.dumps(manifest))
    (skill_dir / "body.md").write_text("# Demo\n\nBody text.\n")
    (skill_dir / "steps" / "01.md").write_text("## Step 1\n\nDo the thing.\n")
    return skill_dir


class TestCanonicalize:
    def test_normalises_line_endings(self):
        assert canonicalize("a\r\nb") == "a\nb\n"

    def test_strips_trailing_whitespace(self):
        assert canonicalize("a   \nb\t") == "a\nb\n"

    def test_collapses_blank_line_runs(self):
        assert canonicalize("a\n\n\n\n\nb") == "a\n\nb\n"

    def test_is_idempotent(self):
        once = canonicalize("a\r\n\n\n  b  \n\n")
        assert canonicalize(once) == once

    def test_cosmetic_edits_do_not_change_the_digest(self):
        # The property the whole drift-detection story rests on.
        assert digest_of(canonicalize("a\n\nb")) == digest_of(canonicalize("a\r\n\n\n\nb   "))


class TestCompile:
    def test_emits_frontmatter_and_all_fragments(self, tmp_path):
        result = compile_skill(make_skill(tmp_path))
        assert result.text.startswith("---\nname: demo\n")
        assert "Body text." in result.text
        assert "Do the thing." in result.text

    def test_step_order_follows_the_manifest_not_the_filesystem(self, tmp_path):
        skill_dir = make_skill(tmp_path)
        (skill_dir / "steps" / "02.md").write_text("## Second\n")
        manifest = json.loads((skill_dir / "skill.json").read_text())
        manifest["steps"] = [
            {"id": "02", "file": "steps/02.md"},
            {"id": "01", "file": "steps/01.md"},
        ]
        (skill_dir / "skill.json").write_text(json.dumps(manifest))

        text = compile_skill(skill_dir).text
        assert text.index("## Second") < text.index("## Step 1")

    def test_argument_hint_is_optional(self, tmp_path):
        assert "argument-hint" not in compile_skill(make_skill(tmp_path)).text

    def test_argument_hint_is_emitted_when_present(self, tmp_path):
        skill_dir = make_skill(tmp_path, argument_hint="<thing>")
        assert 'argument-hint: "<thing>"' in compile_skill(skill_dir).text

    def test_description_newlines_are_flattened(self, tmp_path):
        # A raw newline in a YAML scalar would break the frontmatter.
        skill_dir = make_skill(tmp_path, description="Line one.\nLine two. Use when asked.")
        text = compile_skill(skill_dir).text
        header = text.split("---")[1]
        assert header.count("description:") == 1
        assert "Line one. Line two." in text

    def test_same_input_gives_same_digest(self, tmp_path):
        a = compile_skill(make_skill(tmp_path, name="one"))
        b = compile_skill(make_skill(tmp_path, name="one2"))
        # Different names → different frontmatter → different digest.
        assert a.digest != b.digest
        assert compile_skill(tmp_path / "one").digest == a.digest


class TestValidation:
    @pytest.mark.parametrize("missing", ["schema", "name", "description", "steps"])
    def test_missing_required_key_is_an_error(self, tmp_path, missing):
        skill_dir = make_skill(tmp_path)
        manifest = json.loads((skill_dir / "skill.json").read_text())
        del manifest[missing]
        (skill_dir / "skill.json").write_text(json.dumps(manifest))

        with pytest.raises(BuildError, match=missing):
            compile_skill(skill_dir)

    def test_rejects_a_future_schema_version(self, tmp_path):
        skill_dir = make_skill(tmp_path, schema=99)
        with pytest.raises(BuildError, match="schema"):
            compile_skill(skill_dir)

    @pytest.mark.parametrize("bad", ["Demo", "de mo", "demo!", "1demo", ""])
    def test_rejects_names_that_cannot_be_a_directory_or_command(self, tmp_path, bad):
        skill_dir = make_skill(tmp_path)
        manifest = json.loads((skill_dir / "skill.json").read_text())
        manifest["name"] = bad
        (skill_dir / "skill.json").write_text(json.dumps(manifest))

        with pytest.raises(BuildError, match="kebab-case"):
            compile_skill(skill_dir)

    def test_rejects_duplicate_step_ids(self, tmp_path):
        skill_dir = make_skill(tmp_path)
        manifest = json.loads((skill_dir / "skill.json").read_text())
        manifest["steps"] = [
            {"id": "01", "file": "steps/01.md"},
            {"id": "01", "file": "steps/01.md"},
        ]
        (skill_dir / "skill.json").write_text(json.dumps(manifest))

        with pytest.raises(BuildError, match="duplicate"):
            compile_skill(skill_dir)

    def test_missing_step_file_names_the_step(self, tmp_path):
        skill_dir = make_skill(tmp_path)
        (skill_dir / "steps" / "01.md").unlink()
        with pytest.raises(BuildError, match="01"):
            compile_skill(skill_dir)

    def test_invalid_json_is_reported_not_swallowed(self, tmp_path):
        skill_dir = make_skill(tmp_path)
        (skill_dir / "skill.json").write_text("{ not json")
        with pytest.raises(BuildError, match="invalid JSON"):
            compile_skill(skill_dir)


class TestLint:
    def test_over_budget_description_is_an_error(self, tmp_path):
        skill_dir = make_skill(tmp_path, description="x " * 700 + "Use when asked.")
        assert any("budget" in f.message for f in compile_skill(skill_dir).errors)

    def test_short_description_warns(self, tmp_path):
        skill_dir = make_skill(tmp_path, description="Short. Use when.")
        assert any("chars" in f.message for f in compile_skill(skill_dir).warnings)

    def test_missing_trigger_phrase_warns(self, tmp_path):
        skill_dir = make_skill(
            tmp_path, description="A skill that does a variety of genuinely useful things here."
        )
        assert any("trigger" in f.message for f in compile_skill(skill_dir).warnings)

    def test_unreferenced_step_file_warns(self, tmp_path):
        # The check that catches "I wrote a step and forgot to register it".
        skill_dir = make_skill(tmp_path)
        (skill_dir / "steps" / "99-orphan.md").write_text("## Orphan\n")
        assert any("dead fragment" in f.message for f in compile_skill(skill_dir).warnings)

    def test_empty_step_is_an_error(self, tmp_path):
        skill_dir = make_skill(tmp_path)
        (skill_dir / "steps" / "01.md").write_text("   \n")
        assert any("empty" in f.message for f in compile_skill(skill_dir).errors)


class TestWrite:
    def test_writes_skill_md_under_the_skill_name(self, tmp_path):
        out = tmp_path / "out"
        write_skill(make_skill(tmp_path / "src"), out)
        assert (out / "demo" / "SKILL.md").is_file()

    def test_written_file_rehashes_to_the_reported_digest(self, tmp_path):
        # Uninstall correctness depends on this exact property.
        out = tmp_path / "out"
        compiled = write_skill(make_skill(tmp_path / "src"), out)
        on_disk = (out / "demo" / "SKILL.md").read_text()
        assert digest_of(on_disk) == compiled.digest

    def test_refuses_to_write_a_skill_with_lint_errors(self, tmp_path):
        skill_dir = make_skill(tmp_path / "src", description="x " * 700)
        with pytest.raises(BuildError, match="failed lint"):
            write_skill(skill_dir, tmp_path / "out")


class TestDiscover:
    def test_finds_every_skill_directory(self, tmp_path):
        make_skill(tmp_path, name="alpha")
        make_skill(tmp_path, name="beta")
        (tmp_path / "not-a-skill").mkdir()
        assert [p.name for p in discover(tmp_path)] == ["alpha", "beta"]

    def test_missing_root_is_empty_not_an_error(self, tmp_path):
        assert discover(tmp_path / "nope") == []
