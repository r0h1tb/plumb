# Architecture

How Plumb is put together, and why. If you are changing anything under
`src/plumb/`, read this first — several decisions here look arbitrary until you
know what they are defending against.

---

## The shape of it

Plumb is a **build-and-copy tool**. It compiles markdown, merges some JSON, and
writes the result into a Claude config directory. There is no daemon, no server,
no runtime component. Once `plumb install` finishes, Plumb is not running —
Claude Code is, reading the files Plumb left behind.

```
  repo                          plumb install                 ~/.claude
  ────                          ─────────────                 ─────────

  assets/skills/land/                                         skills/land/
    skill.json      ──┐                                         SKILL.md
    body.md           ├──►  compiler.py  ──────────────────►
    steps/*.md      ──┘     (validate + concat + hash)

  assets/rules/*.md ──────►  rules.py ────────────────────►   plumb/rules/*.md
                             (build index)                     CLAUDE.md
                                                                └ delimited block

  assets/hooks/*.py ──────►  installer.py ────────────────►   plumb/hooks/*.py
  assets/hooks/hooks.json ─► settings.py ─────────────────►   settings.json
  assets/settings.fragment.json  (additive merge)                └ hooks + env

  assets/agents/*.md ─────►                                   agents/*.md

                             every write recorded ─────────►  .plumb-manifest.json
                             (path + sha256)
```

Then, at runtime, Claude Code reads `skills/`, `agents/`, `CLAUDE.md`, and fires
the hooks registered in `settings.json`. Plumb's Python is no longer involved.

---

## Modules

| Module | Owns |
|---|---|
| `__about__.py` | The version. Nothing else, and no imports — `pyproject.toml` reads it statically. |
| `paths.py` | Where the Claude config dir is, where assets are. Fails closed on a bad `CLAUDE_CONFIG_DIR`. |
| `compiler.py` | Fragments → `SKILL.md`. Validation, linting, canonicalisation, hashing. |
| `rules.py` | Rule frontmatter parsing and the `CLAUDE.md` index block. |
| `settings.py` | Additive JSON merge, key pruning, hook install/remove. |
| `manifest.py` | The install record: path → hash. Classifies files as clean / modified / missing. |
| `installer.py` | Orchestration: install, uninstall, status, doctor. |
| `scaffold.py` | `plumb new`. |
| `cli.py` | Argument parsing and terminal output. No logic. |

The dependency direction is one-way: `cli → installer → {compiler, rules, settings, manifest} → paths`.
Nothing lower imports anything higher.

---

## Decisions worth explaining

### Skills are compiled from fragments

A 15k-word skill in one file cannot be reviewed. Split into steps, a diff tells
you *which phase changed*, and a downstream user can replace one step without
forking the skill.

### Frontmatter lives in `skill.json`, not in the markdown

This is the part people find surprising. Frontmatter embedded in prose cannot be
validated before it reaches the agent — a blown description budget or a missing
trigger phrase produces a skill that silently never loads, and nothing tells you.

Moving it into a JSON manifest makes the compiler the owner of frontmatter
emission, so those become build failures:

```
FAIL land   description is 1340 chars, budget is 1024. It loads every turn — trim it.
WARN land   07-extra.md exists but no step references it — dead fragment
```

The dead-fragment check exists because "wrote a step, forgot to register it" is
the single easiest mistake to make in this format.

### Canonicalisation before hashing

`compiler.canonicalize` normalises line endings, strips trailing whitespace, and
collapses blank-line runs — then the digest is taken.

This is load-bearing for uninstall. A file written by Plumb must re-hash to the
digest Plumb recorded, or uninstall would classify its own file as "user-edited"
and refuse to remove it. `test_written_file_rehashes_to_the_reported_digest` is
the test that pins this.

### Rules are indexed, not inlined

Standards go on disk. `CLAUDE.md` gets a table naming each file and the condition
under which it is worth reading.

The alternative — pasting every standard into always-on context — bills you for
twelve languages you do not use on every single turn. The table costs a few
hundred tokens; the rules cost nothing until they are relevant.

`when:` is deliberately prose rather than a glob. The agent already knows what
file it is about to edit, and a sentence generalises better than a pattern list.

### The managed block

Everything Plumb writes into `CLAUDE.md` sits between `<!-- plumb:begin -->` and
`<!-- plumb:end -->`. Text before and after is preserved verbatim on update and
on uninstall. Users write things in that file; destroying them would be
unforgivable, and it is the kind of bug that is only noticed much later.

### The install manifest

Every file written is recorded as `path → sha256`. Uninstall then has three
cases:

| Digest | Meaning | Action |
|---|---|---|
| matches | we wrote it, nobody touched it | remove |
| differs | you edited it after install | **keep**, and report |
| file gone | already removed | nothing |

A tool that installs into your home directory and cannot distinguish its own
files from yours has no business deleting anything. Most either leak files
forever or blow away your edits; this is the third option.

### Settings ownership carries forward across re-installs

Non-obvious, and a real bug that shipped once. On a re-install the fragment's
keys already hold our values, so the merge reports them as neither *added* nor
*conflicting*. Without explicitly copying `settings_keys` from the previous
manifest, the second install forgets which keys it owns, and uninstall leaves
them behind. See `test_reinstall_then_uninstall_still_removes_settings_keys`.

### `settings.json` is reformatted, not byte-preserved

Rewriting a JSON file necessarily reformats it. Every key, value, and top-level
key order survives; indentation and whitespace do not. `CLAUDE.md`, by contrast,
*is* preserved byte-for-byte outside the managed block, because it is edited as
text rather than parsed.

---

## Hooks

Hooks are separate processes spawned by Claude Code, one per matching tool call.
They live in `assets/hooks/` and are copied to `<config>/plumb/hooks/` verbatim.

They are **not** part of the `plumb` package and cannot import it. They put their
own directory on `sys.path` and import siblings from `_lib/` and `_checkers/`.
This is why they carry an `E402` per-file ignore, and why the hook tree ships as
package *data* rather than as modules.

### Four rules for every hook

1. **Never raise.** `_lib/io.run` swallows every exception. A hook that crashes
   degrades the session it was meant to help; a hook that silently does nothing
   is the correct failure direction.
2. **Never block.** Findings go out as `additionalContext`. A blocking gate gets
   routed around, and one that fires on the wrong thing teaches everyone to
   ignore hook output — including the finding that mattered.
   `stop_guard` is the single exception, and it is bounded (one hold per
   artefact) and documents its own escape hatch in the message it prints.
3. **Detect before executing.** No ruff config in the project → do not run ruff.
   Reporting findings from a tool the team chose not to use is pure noise.
4. **Stay quiet.** No output at all unless there is something to act on.

### Cross-process state

`_lib/state.py` exists because of a bug worth remembering: **Python randomises
string hashing per process.** Every hook invocation is a fresh process, so a
marker file keyed on `hash(session)` gets a different name every time and
"only once per session" silently fires every time.

Markers are keyed with `hashlib` instead. `test_key_is_stable_across_processes`
spawns three subprocesses and asserts they agree.

---

## Testing

| File | Covers |
|---|---|
| `test_compiler.py` | Manifest validation, lint rules, canonicalisation, digests |
| `test_installer.py` | Merge, prune, hooks, managed block, install/uninstall round trips |
| `test_hooks.py` | Hook behaviour, dedup, and survival under junk input |
| `test_packaging.py` | Assets present and valid, packaging config, version single-sourcing |

`test_installer.py` is load-bearing: if any test in it fails, Plumb is not safe
to install. Do not weaken one to make a change pass.

CI adds what unit tests cannot: a real `python -m build`, an artefact-hygiene
check, a wheel installed into a clean venv, and the install → reinstall →
uninstall round trip on both Linux and macOS.

---

## Deliberate non-goals

Scope discipline is why this stays auditable in an afternoon.

- **No runtime dependencies.** Every one is a supply-chain decision made on
  behalf of everyone who installs this.
- **No network access.** Install is a local file copy. There is nowhere to phone.
- **No compiled binaries.** Everything shipped is readable.
- **No permission weakening.** Plumb never sets `bypassPermissions`. `doctor`
  warns if something else did.
- **No state outside the config dir**, except short-lived marker files in the
  system temp directory.
