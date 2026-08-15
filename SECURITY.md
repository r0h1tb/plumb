# Security Policy

## Supported versions

Plumb is pre-1.0. Only the latest release receives fixes.

| Version | Supported |
|---------|-----------|
| 0.1.x   | ✅ |
| < 0.1   | ❌ |

## Reporting a vulnerability

**Do not open a public issue.**

Use GitHub's private vulnerability reporting: **[Security → Report a vulnerability][advisory]**.

That channel is private, is visible only to the maintainers, and lets us open a
draft advisory and a fix on a private fork before anything is disclosed. There is
deliberately no published email address — it would be scraped, and it would give
you a worse experience than the advisory flow.

Please include:

- what an attacker can achieve, and what access they need to start
- reproduction steps, ideally a minimal case
- affected version (`plumb --version`) and OS
- anything you have already ruled out

**What to expect:** acknowledgement within 72 hours, an assessment within 7 days,
and a fix released before public disclosure. You will be credited in the advisory
and the changelog unless you would rather not be.

[advisory]: https://github.com/r0h1tb/plumb/security/advisories/new

## Threat model

Plumb writes files into your Claude Code config directory and registers hooks that
execute on your machine. That makes the following in scope.

### In scope

| Class | Example |
|---|---|
| **Escaping the config directory** | An install or uninstall that writes to or deletes a path outside the target config dir |
| **Destroying user data** | Uninstall removing a file the user authored or edited; a settings merge overwriting a user's value |
| **Weakening security posture** | Any code path that sets `bypassPermissions`, disables approval prompts, or loosens permissions |
| **Arbitrary code execution** | A crafted skill, rule, manifest, or project file that causes Plumb or a hook to execute attacker-controlled code |
| **Command injection in hooks** | Malicious file paths or project config reaching a subprocess unsafely |
| **Exfiltration** | Any network call. Plumb makes none; one appearing is a vulnerability, not a feature |
| **Supply chain** | A dependency appearing in `pyproject.toml`. Runtime dependencies are zero by design |

### Out of scope

- Vulnerabilities in Claude Code itself — report those to
  [Anthropic](https://github.com/anthropics/claude-code/security).
- Vulnerabilities in linters Plumb invokes (`ruff`, `eslint`, `gofmt`) — report
  upstream. Plumb only runs a linter the project has already configured.
- The consequences of running an agent with elevated permissions you configured
  yourself. Plumb warns about `bypassPermissions` in `plumb doctor`; it does not
  set it.
- Skills or rules *you* install from third parties. Plumb compiles and installs
  what you point it at; review it like any other code.

## Design decisions that limit blast radius

These are deliberate and enforced by tests — a PR that breaks one will not be
merged.

1. **Zero runtime dependencies.** Nothing to compromise upstream.
2. **No network access.** Install is a local file copy; there is nowhere to phone.
3. **No compiled binaries.** Everything shipped is readable Python and markdown.
4. **Hash-verified uninstall.** Files are removed only when their hash matches what
   was installed. Anything you edited is kept and reported. `settings.json` keeps
   every key and value (formatting is re-serialised); `CLAUDE.md` is byte-exact
   outside the managed block.
5. **Additive settings merge.** An existing key is never overwritten.
6. **Delimited memory edits.** `CLAUDE.md` changes are confined to a
   `<!-- plumb:begin -->` block.
7. **Hooks never raise and never block.** A failing hook degrades to doing nothing.

Verify any install before it happens:

```bash
plumb install --dry-run   # every change, written nowhere
plumb status              # what is installed, and what drifted
plumb doctor              # environment and posture check
```
