## Step 5 — Verify against the plan

Every task is ticked. That is not the same as the plan being satisfied — a task
list can be completed while the thing it was for does not work.

### 5.1 Run the real thing

Execute what you built, the way a user would. Record the result. A green suite
with a broken feature is a common and embarrassing outcome, and this is the step
that catches it.

### 5.2 Rule the definition of done

Take each criterion from the plan and rule it explicitly against evidence:

```markdown
| Definition of done | Verdict | Evidence |
|---|---|---|
| Mobile clients authenticate with a bearer token | PASS | curl with Bearer → 200 + correct user |
| Existing cookie sessions unaffected | PASS | 41 session tests green; manual login OK |
| Invalid token returns 401, not 500 | FAIL | returns 500 — unhandled decode error |
```

Insufficient evidence is a FAIL, not an "unknown". Fix the failures and re-rule.

### 5.3 Read the whole diff

Once, top to bottom, as a reviewer who did not write it. You are looking for what
you added by accident: debug prints, commented-out code, a widened exception, a
weakened assertion, a file that should not be in the change.

This catches things no test catches, because tests check what you thought to check.

### 5.4 Then the gate

Lint, types, build, full suite. The hooks have been warning as you edited, so this
should be quiet.

### 5.5 Close it out

Set `Status: VERIFIED` in the plan file and report:

```markdown
**Bearer auth** — VERIFIED. 4/4 tasks, `docs/plans/2026-08-15-bearer-auth.md`.

Definition of done: 3/3 pass (the 401 case needed a follow-up commit —
`middleware/session.py:67` was letting a decode error escape as a 500).

Deviated from plan: T2 extracts the token in the router rather than the
middleware — the middleware runs before body parsing. You approved this mid-run.

Not covered: token refresh, out of scope by design.
```

Report what deviated and what was not covered. A verification that lists only
successes has not verified anything — it has summarised the happy path.
