# Changelog

All notable changes to this project are documented here.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

Because Plumb writes into your Claude config directory, entries call out anything
that changes **what lands on disk** or **what is removed on uninstall** — those are
the changes that can surprise you.

## [Unreleased]

### Fixed

- **The ESLint checker was broken on ESLint 9.** It asked for the `compact`
  formatter, which was removed from core in v9, so instead of findings it printed
  an install-this-package error — on *every* edit, including files with nothing
  wrong. Now uses `--format json`, which is stable across versions, and renders one
  line per finding. A broken eslint config is now silent rather than shouted about
  on every keystroke.
- A `settings.json` that could not be parsed produced a **stack trace** instead of
  the actionable message `SettingsError` carries. `SettingsError` inherits from
  `Exception`, not `ValueError`, so it escaped the CLI's handler. `install`,
  `uninstall` and `doctor` now all report it cleanly and exit 2, and the corrupt
  file is still never overwritten.
- CLI errors printed above the output they referred to, because stderr is
  unbuffered and stdout is not. stdout is now flushed first.

### Added

- Strict `mypy` in CI for both the package and the hook tree, making the
  `Typing :: Typed` classifier and the shipped `py.typed` a checked promise
  rather than a decorative one.
- A coverage floor of 85% (currently 91%), enforced on the canonical interpreter.
- Tests for `paths.claude_config_dir` fail-closed behaviour, the CLI, the
  scaffolder, and every language checker — the last exercised against the real
  `ruff`, `eslint`, `gofmt` and `rustfmt` binaries. A CI job installs all four
  and **fails if any checker test skips**, so an unverified checker cannot look
  like a passing one.
- `docs/RELEASING.md`, and a release workflow that still produces a GitHub
  release when PyPI Trusted Publishing is not yet configured.

## [0.1.0] — 2026-08-15

First public release.

### Added

- **Five workflow skills.** `/land` (goal-and-loop with an oracle criterion),
  `/plan` (approve-then-build), `/fix` (root-cause with a failing test first),
  `/groundwork` (learn a project's conventions), `/distill` (turn a session into a
  reusable skill).
- **Evidence ledger.** Runs record a table of what was actually executed and what
  came back. Verdicts cite it by ID; a verdict with no citation fails.
- **Six rules**, loaded on demand through an index table in `CLAUDE.md` rather than
  pasted into every turn.
- **Four hooks.** `quality_gate` (runs the linter your project configured),
  `test_first` (notes a source file with no test, once per file per session),
  `stop_guard` (holds a session open while a run is mid-contract, once per
  artefact), `session_context` (re-orients after a compact). None of them blocks an
  edit.
- **`plumb-diff-review`** subagent for an independent read of a diff.
- **Skill compiler.** `plumb build` assembles `skill.json` + `body.md` + `steps/`
  into a `SKILL.md`, validating frontmatter and linting for over-budget
  descriptions, missing trigger phrases, and unreferenced step files.
- **CLI:** `install`, `uninstall`, `status`, `doctor`, `build`, `new`.

### Security

- Plumb **never sets `bypassPermissions`** and never modifies your permission mode.
  A test asserts it; `plumb doctor` warns if anything else has set it.
- Settings merging is additive — a key you already set is reported, never
  overwritten.
- Uninstall hashes every installed file and **refuses to delete one you edited**
  unless `--force` is passed. `CLAUDE.md` is restored byte-for-byte outside the
  managed block; `settings.json` keeps every key, value and top-level ordering,
  though rewriting it necessarily re-serialises the formatting.
- Edits to `CLAUDE.md` are confined to a delimited `<!-- plumb:begin -->` block.
- No network access, no telemetry, no account, and zero runtime dependencies.

[Unreleased]: https://github.com/r0h1tb/plumb/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/r0h1tb/plumb/releases/tag/v0.1.0
