# Releasing

Cutting a release is: bump one file, write the changelog, tag, push. CI does the
rest — and refuses to publish if any of those three disagree with each other.

---

## One-time setup: PyPI Trusted Publishing

Do this once, before the first tag. It replaces a long-lived API token with
short-lived OIDC credentials minted per workflow run, so **there is no secret
stored in this repository** and nothing to leak or rotate.

### 1. Create a pending publisher on PyPI

The project does not exist on PyPI yet, so use the *pending* publisher form —
it lets the first upload create the project.

1. Sign in at [pypi.org](https://pypi.org) and go to
   **[Publishing → Add a pending publisher](https://pypi.org/manage/account/publishing/)**.
2. Fill in exactly:

   | Field | Value |
   |---|---|
   | PyPI Project Name | `plumb-cli` |
   | Owner | `r0h1tb` |
   | Repository name | `plumb` |
   | Workflow name | `release.yml` |
   | Environment name | `pypi` |

   All five must match or the upload is rejected. The environment name is the
   one most often left blank by mistake — it is required here because the
   workflow declares `environment: name: pypi`.

### 2. The GitHub environment — already done

The **`pypi`** environment exists, restricted to `v*` tags. Nothing to do, and no
secrets live in it. That is the point of Trusted Publishing.

One thing worth adding by hand, under **Settings → Environments → pypi**:

- **Required reviewers: yourself.** Publishing then pauses for a click. It is the
  last point at which a bad release can be stopped, and it costs one second.

### 3. Flip the publish gate

Publishing is gated on a repository variable so that a tag cuts a clean release
before the setup above exists, instead of failing on an opaque OIDC error:

```bash
gh variable set PYPI_PUBLISH --body true
```

Until this is `true`, the `Publish to PyPI` job is skipped and the release notes
tell readers to install the attached wheel instead.

### 4. Verify before you rely on it

```bash
gh workflow run release.yml -f dry_run=true
```

Builds, checks metadata and installs the wheel into a clean venv — without
publishing. Do this once so the first real tag is not also the first time the
workflow has ever run.

---

## Cutting a release

```bash
# 1. Bump the single source of truth
$EDITOR src/plumb/__about__.py          # __version__ = "0.2.0"

# 2. Move [Unreleased] entries under a new "## [0.2.0] — YYYY-MM-DD" heading
$EDITOR CHANGELOG.md

# 3. Prove it locally
make check && make roundtrip && make dist

# 4. Land it
git commit -am "chore(release): 0.2.0"
git push

# 5. Tag — this is what triggers the release
git tag -a v0.2.0 -m "v0.2.0"
git push origin v0.2.0
```

### What the workflow checks before publishing anything

| Gate | Fails when |
|---|---|
| Tag matches code | `v0.2.0` but `__about__.__version__` says something else |
| Changelog entry exists | no `## [0.2.0]` heading in `CHANGELOG.md` |
| Lint, strict types, tests | any of them red |
| Skills compile | `plumb build` reports an error |
| Metadata valid | `twine check --strict` complains |
| Distribution clean | any `.pyc` or `__pycache__` in the wheel or sdist |
| Wheel actually works | installing it into a clean venv and running `plumb install` fails |

Only then does it publish to PyPI and create the GitHub release, with notes
extracted from the changelog section for that version.

---

## Versioning

[Semantic Versioning](https://semver.org). Pre-1.0, so the minor version carries
breaking changes.

Because Plumb writes into a user's config directory, treat these as **breaking**
even though they are not API changes:

- Changing where an asset is installed
- Changing the managed-block markers in `CLAUDE.md`
- Changing the install-manifest schema
- Removing or renaming a skill

Each risks an upgrade that leaves orphaned files behind or an uninstall that no
longer recognises what it installed. If one is unavoidable, say so in the
changelog under a `### Changed` heading with the word **breaking**, and make sure
`plumb doctor` reports the mismatch rather than staying silent.

---

## If a release goes wrong

**Before it published** — delete the tag and start over:

```bash
git tag -d v0.2.0 && git push --delete origin v0.2.0
```

**After it published** — PyPI does not allow re-uploading a version, even after
deletion. Do not try to reuse the number. Fix forward:

```bash
# bump to 0.2.1, changelog, tag, push
```

If the bad release is actively harmful, [yank it on PyPI](https://pypi.org/help/#yanked)
rather than deleting it. Yanking leaves existing pinned installs working while
keeping new resolutions away from it; deleting breaks anyone who pinned it.
