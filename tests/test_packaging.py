"""Packaging invariants.

A wheel that installs cleanly but is missing its assets fails at the worst
possible moment — on someone else's machine, after `pip install`. These tests
assert the shape of what ships, so a packaging regression is caught here rather
than in a bug report.

The distribution artefacts themselves (no bytecode in the wheel, metadata valid)
are checked by the `package` job in CI, which is the only place a build happens.
"""

from __future__ import annotations

import json
import re

import pytest

from plumb import __version__, paths
from plumb.compiler import compile_skill, discover

ASSETS = paths.assets_dir()
# src/plumb/assets -> src/plumb -> src -> repo root. Absent when running from
# an installed wheel, which is why the repo-only tests below skip explicitly.
REPO_ROOT = ASSETS.parents[2]

EXPECTED_SKILLS = {"land", "plan", "fix", "groundwork", "distill"}
EXPECTED_HOOKS = {"quality_gate", "test_first", "stop_guard", "session_context"}


class TestAssetsArePresent:
    def test_assets_directory_ships_with_the_package(self):
        assert ASSETS.is_dir(), f"assets missing from the installed package at {ASSETS}"

    def test_every_expected_skill_is_present(self):
        found = {d.name for d in discover(ASSETS / "skills")}
        assert found == EXPECTED_SKILLS

    def test_every_skill_has_its_fragments(self):
        for skill_dir in discover(ASSETS / "skills"):
            manifest = json.loads((skill_dir / "skill.json").read_text())
            assert (skill_dir / "body.md").is_file(), f"{skill_dir.name}: body.md missing"
            for step in manifest["steps"]:
                assert (skill_dir / step["file"]).is_file(), (
                    f"{skill_dir.name}: {step['file']} missing — a packaging filter dropped it"
                )

    def test_every_expected_hook_is_present(self):
        found = {p.stem for p in (ASSETS / "hooks").glob("*.py")}
        assert found >= EXPECTED_HOOKS

    def test_hook_support_modules_ship_too(self):
        # These are imported by the hooks at runtime; a filter that only matched
        # top-level *.py would leave the hooks importing nothing.
        assert (ASSETS / "hooks" / "_lib" / "io.py").is_file()
        assert (ASSETS / "hooks" / "_lib" / "project.py").is_file()
        assert (ASSETS / "hooks" / "_lib" / "state.py").is_file()
        assert (ASSETS / "hooks" / "_checkers" / "registry.py").is_file()

    def test_json_assets_ship(self):
        assert (ASSETS / "hooks" / "hooks.json").is_file()
        assert (ASSETS / "settings.fragment.json").is_file()

    def test_rules_and_agents_ship(self):
        assert len(list((ASSETS / "rules").glob("*.md"))) >= 6
        assert len(list((ASSETS / "agents").glob("*.md"))) >= 1


class TestPackagingConfig:
    """Guards the config that keeps build artefacts out of a release.

    Bytecode in the *source tree* is harmless and expected — hooks are executed
    as scripts during development. What matters is that it cannot reach a wheel.
    The built artefacts are checked by the `package` job in CI; these tests check
    the two settings that make that possible, so a regression is caught at review
    time rather than at release time.
    """

    @staticmethod
    def _pyproject():
        tomllib = pytest.importorskip("tomllib", reason="tomllib is 3.11+; this is a config-hygiene check")
        path = REPO_ROOT / "pyproject.toml"
        if not path.is_file():
            pytest.skip("running from an installed wheel, not the repo")
        return tomllib.loads(path.read_text(encoding="utf-8"))

    def test_include_package_data_is_off(self):
        # setuptools defaults this to true under pyproject metadata, which sweeps
        # in whatever sits in the package tree — including __pycache__.
        setuptools = self._pyproject()["tool"]["setuptools"]
        assert setuptools.get("include-package-data") is False

    def test_no_package_data_pattern_can_match_bytecode(self):
        patterns = self._pyproject()["tool"]["setuptools"]["package-data"]["plumb"]
        assert patterns, "package-data is empty — a wheel would ship no assets"
        for pattern in patterns:
            assert not pattern.endswith(("*", ".pyc")), (
                f"{pattern!r} is open-ended and could sweep in build artefacts; enumerate extensions instead"
            )


class TestShippedContentIsValid:
    @pytest.mark.parametrize("skill_dir", discover(ASSETS / "skills"), ids=lambda p: p.name)
    def test_every_shipped_skill_compiles_without_error(self, skill_dir):
        compiled = compile_skill(skill_dir)
        assert not compiled.errors, [f.message for f in compiled.errors]

    @pytest.mark.parametrize("skill_dir", discover(ASSETS / "skills"), ids=lambda p: p.name)
    def test_every_shipped_skill_is_lint_clean(self, skill_dir):
        # Warnings are allowed from contributors but not from what we ship.
        compiled = compile_skill(skill_dir)
        assert not compiled.warnings, [f.message for f in compiled.warnings]

    def test_every_rule_declares_title_and_when(self):
        from plumb.rules import parse_frontmatter

        for path in (ASSETS / "rules").glob("*.md"):
            meta, body = parse_frontmatter(path.read_text(encoding="utf-8"))
            assert meta.get("title"), f"{path.name}: no title"
            assert meta.get("when"), f"{path.name}: no 'when' — it would never be read"
            assert body.strip(), f"{path.name}: empty body"

    def test_hooks_json_references_only_hooks_that_exist(self):
        spec = json.loads((ASSETS / "hooks" / "hooks.json").read_text())
        for groups in spec.values():
            for group in groups:
                for entry in group["hooks"]:
                    match = re.search(r"([\w/]+\.py)", entry["command"])
                    assert match, entry["command"]
                    name = match.group(1).split("/")[-1]
                    assert (ASSETS / "hooks" / name).is_file(), f"hooks.json points at missing {name}"

    def test_hooks_json_uses_the_path_placeholder(self):
        # The installer substitutes {{HOOKS}}; a hardcoded path would work on the
        # author's machine and nowhere else.
        raw = (ASSETS / "hooks" / "hooks.json").read_text()
        assert "{{HOOKS}}" in raw
        assert "/Users/" not in raw and "/home/" not in raw

    def test_settings_fragment_never_weakens_permissions(self):
        raw = (ASSETS / "settings.fragment.json").read_text()
        assert "bypassPermissions" not in raw
        assert "permissions" not in json.loads(raw)


class TestVersion:
    def test_version_is_semver(self):
        assert re.fullmatch(r"\d+\.\d+\.\d+(?:[-+].+)?", __version__), __version__

    def test_every_module_reports_the_same_version(self):
        from plumb import __about__, cli, installer

        assert installer.__version__ == __about__.__version__
        assert cli.__version__ == __about__.__version__

    def test_only_one_file_declares_a_version_literal(self):
        # Equality above would still pass if two files happened to hold the same
        # literal — which is exactly the state that drifts at the next release.
        # The real invariant is that __about__.py is the only place it is written.
        src = REPO_ROOT / "src"
        if not src.is_dir():
            pytest.skip("running from an installed wheel, not the repo")

        pattern = re.compile(r"^__version__\s*=\s*[\"']", re.MULTILINE)
        declaring = [
            path.relative_to(REPO_ROOT).as_posix()
            for path in src.rglob("*.py")
            if pattern.search(path.read_text(encoding="utf-8"))
        ]
        assert declaring == ["src/plumb/__about__.py"], (
            f"version literal declared in more than one place: {declaring}"
        )

    def test_pyproject_reads_the_version_from_that_file(self):
        pyproject = REPO_ROOT / "pyproject.toml"
        if not pyproject.is_file():
            pytest.skip("running from an installed wheel, not the repo")
        raw = pyproject.read_text(encoding="utf-8")
        assert 'version = { attr = "plumb.__about__.__version__" }' in raw
        assert 'dynamic = ["version"]' in raw

    def test_changelog_documents_the_current_version(self):
        changelog = REPO_ROOT / "CHANGELOG.md"
        if not changelog.is_file():
            pytest.skip("running from an installed wheel, not the repo")
        assert f"## [{__version__}]" in changelog.read_text(encoding="utf-8")
