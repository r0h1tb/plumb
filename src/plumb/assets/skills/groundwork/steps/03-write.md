## Step 3 — Write the rules

### 3.1 One file per concern

Create `.claude/plumb/rules/` in the project. Each file gets the same frontmatter
Plumb's own rules use:

```markdown
---
title: Python
when: editing Python files (*.py)
---

# Python — this project

Tests live in `tests/`, mirroring the package tree. `pytest`, no unittest classes.

Errors: raise the domain exceptions in `app/errors.py`. Never raise bare
`Exception`; never `except: pass` — `app/errors.py:12` explains why.

Async: everything under `app/api/` is async. `app/jobs/` is sync and deliberately
so — the queue driver is not async-safe.

Not worth converting: `app/legacy/` is untyped and stays that way.
```

The `when:` line is what the index shows and what tells Claude whether to open the
file. Make it concrete: *"editing Python files (\*.py)"*, not *"for Python work"*.

Name files for the trigger, not the topic: `python.md`, `frontend.md`,
`migrations.md`, `testing.md`.

### 3.2 Keep each under ~150 lines

A rule file that grows past that is several rules, and it will be read less
carefully as one. Split it.

### 3.3 Write the index into the project's CLAUDE.md

Add a delimited block so a person's own notes are preserved around it:

```markdown
<!-- plumb:begin -->
## Project rules

Read one when its condition matches the work — not all of them.

| Read this | When |
| --- | --- |
| `.claude/plumb/rules/python.md` | editing Python files (*.py) |
| `.claude/plumb/rules/migrations.md` | adding or editing a database migration |
<!-- plumb:end -->
```

Anything outside the markers is the user's and stays untouched. Re-running
`/groundwork` replaces only what is between them.

### 3.4 Verify before claiming

For each rule you wrote, confirm the file or line it cites actually exists. A rule
pointing at `app/errors.py:12` when that file has 8 lines makes every other rule
suspect.

### 3.5 Report

```markdown
**Groundwork done** — 4 rules in `.claude/plumb/rules/`, index in `CLAUDE.md`.

- `python.md` — pytest layout, domain exceptions, the async/sync split
- `frontend.md` — component structure, the two state patterns and which is current
- `migrations.md` — the review requirement, and why `0031` is never re-run
- `testing.md` — fixture conventions, what is integration vs unit here

**Contradiction found:** error handling differs between `internal/api/` (wraps
with `%w`) and `internal/worker/` (bare). Documented both; did not pick one.

**Could not determine:** background job conventions — three files, three patterns.

Re-run after the architecture changes. Rules that go stale are worse than no rules.
```
