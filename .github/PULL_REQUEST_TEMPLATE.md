<!--
Thanks for the PR. Keep it to one change — a diff that fixes a bug and renames
three things cannot be reviewed, so it gets read carelessly or not at all.
-->

## What this changes

<!-- One or two sentences. The diff shows what; say why. -->

## Why

<!-- The problem underneath. If it fixes an issue: "Fixes #123". -->

## Evidence

<!--
This project's whole premise is that a claim without evidence is not a result,
so the same standard applies to its own PRs. Paste what you actually ran.
"Tests pass" is a claim; the output is a result.
-->

```
$ make check

```

**Verified manually:**

<!-- e.g. "plumb install --dry-run against a config dir with an existing
     settings.json — the `model` key was reported as kept, not overwritten." -->

**Not verified:**

<!-- The honest line. "Only tested on macOS", "eslint path untested — no Node
     here". Naming a gap is not a weakness in a PR; hiding one is. -->

## Type of change

- [ ] Bug fix
- [ ] New feature
- [ ] Skill or rule prose
- [ ] Docs
- [ ] Refactor / internal
- [ ] Breaking change

## Checklist

- [ ] `make check` passes (lint, format, tests, skill build)
- [ ] Tests added or updated for the behaviour that changed
- [ ] `CHANGELOG.md` updated under `## [Unreleased]` if user-visible
- [ ] Commit messages follow Conventional Commits

**If this touches install, uninstall, settings, or the manifest:**

- [ ] Round trip verified (`make roundtrip`): install → re-install → uninstall
      leaves `CLAUDE.md` byte-identical and every `settings.json` key and value
      intact
- [ ] A file the user edited is still kept by uninstall

**These are non-negotiable** (see [CONTRIBUTING.md](../CONTRIBUTING.md)):

- [ ] No new runtime dependency
- [ ] No network access
- [ ] Does not set `bypassPermissions` or otherwise weaken permissions
- [ ] Any new hook stays silent when it has nothing to say, and cannot raise
