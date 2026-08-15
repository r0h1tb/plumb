## Step 1 — Survey

### 1.1 What already exists

Before generating anything, read what is already written:

- `CLAUDE.md`, `AGENTS.md`, `.cursorrules`, `.github/copilot-instructions.md`
- `CONTRIBUTING.md`, `README.md`
- `.claude/plumb/rules/` from a previous run

Existing content is a starting point and a constraint: **never silently overwrite
prose a human wrote.** If a previous run generated rules, you are updating them; if
a person wrote them, you are respecting them and asking before changing.

### 1.2 The shape of the project

Establish, by reading rather than guessing:

| Question | Where to look |
|---|---|
| Language(s) and version | manifest files, `.python-version`, `go.mod`, `package.json` engines |
| Package manager | lockfile — the lockfile is the truth, not the README |
| Test framework and layout | test config, then an actual test file |
| Lint / format / typecheck | config files, plus what CI runs |
| Build and run | CI workflow, Makefile, scripts section |
| Entry points | `main`, `app`, `cmd/`, the server bootstrap |
| Directory meaning | read one representative file per top-level directory |

**CI is the most reliable source in the repo.** The README says what someone
intended a year ago; the CI workflow says what actually has to pass today.

### 1.3 Sample, don't skim

Pick 5–10 files that carry real weight — a core module, a recent feature, a test, a
migration — and read them properly. Ten files read carefully teach you more about
conventions than two hundred skimmed.

Bias toward **recently changed** files. Convention drifts, and the current
convention is whatever the last six months look like, not whatever the oldest file
in the repo does.
