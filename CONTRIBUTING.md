# Contributing to Plumb

Thanks for considering it. This document covers how to get set up, what the
project will and won't accept, and the few rules that are stricter than usual.

By participating you agree to the [Code of Conduct](CODE_OF_CONDUCT.md).

---

## Setup

```bash
git clone https://github.com/r0h1tb/plumb && cd plumb
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"

make check          # lint + tests + skill build; run this before every push
```

No `make`? Every target is one command:

```bash
.venv/bin/ruff check src tests
.venv/bin/ruff format --check src tests
.venv/bin/mypy                        # strict; the package advertises py.typed
.venv/bin/python -m pytest tests/ -q
.venv/bin/python -m plumb.cli build
```

`make cov` enforces the coverage floor. It is a floor, not a target — raise it
when the real number moves up, never lower it to make a red build green.

Testing a change against your own Claude Code install:

```bash
plumb install --dry-run    # see the diff first, always
plumb install
plumb status               # confirms nothing drifted
```

---

## The rules that are stricter than usual

These exist because Plumb writes into your home directory and injects text into
every Claude Code turn. Both are places where sloppiness is expensive.

### 1. Never weaken the user's security posture

Plumb does not set `bypassPermissions`, does not disable prompts, does not add
network calls, and does not add runtime dependencies. A PR that does any of these
will be declined regardless of how useful the feature is.

If you genuinely need a dependency, open an issue first and make the case. The
current answer is zero, and the bar for changing that is high — every dependency
is a supply-chain decision made on behalf of everyone who installs this.

### 2. Hooks must be silent, fast, and unkillable

A hook runs on every matching tool call, in a separate process, and its output
lands in a context window someone is paying for.

- **Silent unless there is something to say.** No "checked, all good" output ever.
- **Detect before executing.** No ruff config in the project → do not run ruff.
  Reporting findings from a tool the team chose not to use is how people learn to
  ignore hook output entirely.
- **Never raise.** `_lib/io.run` swallows everything on purpose. A broken hook must
  degrade to doing nothing, never to breaking the session.
- **Never block an edit.** Report through `additionalContext`. The one exception is
  `stop_guard`, which is bounded to one hold per artefact and documents its own
  escape hatch in the message it prints.
- **Fast.** A few seconds at most. Use the timeout in `_lib/project.run`.

### 3. Rules must be non-obvious

Rule files are read by a model that already knows how to program. "Write
meaningful variable names" is noise that costs tokens.

The test: **would a competent developer get this right without being told?** If
yes, it does not go in.

| Rejected | Accepted |
|---|---|
| "Write tests for your code" | "Tests live beside the module as `_test.go`, not in a `tests/` tree" |
| "Handle errors properly" | "Errors wrap with `%w`; bare `errors.New` is rejected in review" |

### 4. Skill prose is instructions, not documentation

Skills are read by an agent about to act. Write imperatives, and attach the
consequence to anything that could go wrong.

- ❌ "This step verifies the change."
- ✅ "Run the command the user ran, with their input. A passing unit test is not proof."

---

## Working on skills

Skills are compiled from fragments — never edit a `SKILL.md` directly, it is a
build artefact.

```
src/plumb/assets/skills/land/
├── skill.json      # metadata + ordered steps (the contract)
├── body.md         # orchestrator prose, no frontmatter
└── steps/
    ├── 01-goal.md
    └── …
```

```bash
plumb new my-skill     # scaffold one that builds clean immediately
plumb build            # compile + lint everything
```

Frontmatter lives in `skill.json` so the compiler can validate it. `plumb build`
fails on an over-budget description and warns on a missing trigger phrase or a
step file no manifest entry references.

**Adding a step** means adding the file *and* registering it in `skill.json`. The
linter will tell you if you forget:

```
WARN land   07-extra.md exists but no step references it — dead fragment
```

**Keep skills lean.** The five shipped skills total ~10k words. A skill that
sprawls is one that gets skimmed.

---

## Tests

Required for any behaviour change. The suite runs in about a second, so there is
no excuse for skipping it.

Where things go:

| Change | Test file |
|---|---|
| Compiler or linter | `tests/test_compiler.py` |
| Install, uninstall, settings merge | `tests/test_installer.py` |
| Hook behaviour | `tests/test_hooks.py` |
| A language checker | `tests/test_checkers.py` |
| CLI, scaffolding, path resolution | `tests/test_cli.py` |
| What ships in a wheel | `tests/test_packaging.py` |

Two conventions:

- **Name the property, not the method.** `test_uninstall_keeps_files_you_edited`,
  not `test_uninstall_2`.
- **A regression test names the bug in a comment.** Every fix in this repo carries
  one; see `test_reinstall_then_uninstall_still_removes_settings_keys` for the
  shape.

The tests in `tests/test_installer.py` are load-bearing: if any of them fails,
Plumb is not safe to install. Do not weaken one to make a change pass.

---

## Pull requests

1. Branch from `main`.
2. `make check` passes.
3. One change per PR. A diff that fixes a bug *and* renames three things cannot be
   reviewed.
4. Update `CHANGELOG.md` under `## [Unreleased]` for anything user-visible.
5. Fill in the PR template — especially "what did you actually run", which is the
   whole point of this project.

Commit messages follow [Conventional Commits](https://www.conventionalcommits.org/)
(`feat:`, `fix:`, `docs:`, `refactor:`, `test:`, `chore:`). The body says *why*;
the diff already shows *what*.

---

## Reporting bugs

Use the issue templates. For anything touching install or uninstall, include:

```bash
plumb doctor
plumb status
plumb --version && python3 --version
```

For a security issue, do **not** open a public issue — see [SECURITY.md](SECURITY.md).

---

## What this project is not trying to be

Scope discipline is why it stays small and auditable. Out of scope:

- A web dashboard or GUI
- Team sync, cloud storage, accounts, telemetry
- Codex CLI or other-agent support *(a reasoned proposal is welcome, but it would
  roughly double the surface area — open an issue before writing code)*
- A plugin system with runtime dependencies

Bugs, better prose in skills and rules, more language checkers, and better tests
are all very welcome.

---

## Releasing

Maintainers only — see [docs/RELEASING.md](docs/RELEASING.md). Releases are cut
by pushing a tag; CI refuses to publish unless the tag, `__about__.__version__`
and the changelog all agree.
