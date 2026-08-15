## Step 6 — Verify, then hand back

### 6.1 The verification pass

The criteria covered what the goal asked for. This pass covers what it did not —
the ways a change can be correct in the small and wrong in the large.

Scale it to the artefact. A prose change pays almost nothing here; a change to auth
pays all of it. For each layer, either cite a ledger row or write **not run** and
why. There is no third option — silence reads as "passed" and that is the lie this
whole workflow exists to prevent.

| # | Layer | Applies when |
|---|---|---|
| 1 | Test suite, whole project | there are tests |
| 2 | Types / static analysis | the project is typed |
| 3 | Lint and format | a linter is configured |
| 4 | Build / bundle succeeds | there is a build |
| 5 | The artefact actually runs | it is runnable |
| 6 | End-to-end on the real path | there is a UI or an API |
| 7 | Independent read of the full diff | code changed |
| 8 | Docs still true | you changed behaviour someone documented |
| 9 | Regression: something adjacent still works | you touched shared code |

Layer 7 deserves a note: read the **whole** diff, once, as a reviewer who did not
write it. You are looking for what you added by accident — a debug print, a
loosened check, a commented-out test, a file that should not be in the change.

### 6.2 Status

Write one of three, and the rules are strict:

- **`VERIFIED`** — every criterion passed *and* all nine layers are either evidenced
  or explicitly marked not-run-with-reason.
- **`COMPLETE`** — criteria passed, verification was skipped or partial. Nothing
  checked the work beyond the criteria, so nothing certifies it.
- **`UNRESOLVED`** — one or more criteria did not close. Say which, and why.

`VERIFIED` is written by the run, not claimed by it. If you are unsure which
applies, it is not `VERIFIED`.

### 6.3 The report

Hand back a short message — the buildout holds the detail:

```markdown
**<goal>** — VERIFIED

| Criterion | Verdict | Evidence |
|---|---|---|
| p95 under 200ms cold `[oracle]` | PASS | E7: 186ms, 500 req cold |
| No N+1 on list endpoint | PASS | E11: 2 queries for 20 rows |
| Existing search tests unchanged | PASS | E1: 214 passed |

**Task list changed:** T3 split into T3/T8 (auth refresh needed its own migration);
T5 dropped — already handled at `api/routes.py:88`.

**Assumed on your behalf:** "instant" means p95 rather than mean; you were not
around to ask.

**Not verified:** layer 6 (E2E) — no browser available in this environment.

**Misfire check:** measured cold, on the production-sized index, so the warm-cache
misfire from step 1 did not occur.
```

Four things earn their place in every report: **what passed and on what evidence**,
**how the plan changed**, **what you assumed**, and **what you did not check.**

The last one is the one people omit and the one that matters most. A report that
lists only successes is not a report, it is a pitch.

### 6.4 Ending

Set `Status:` in the buildout, leave it on disk, and stop. Do not offer to keep
going, do not open new work. If criteria are unresolved, the user decides what
happens next — that is their call, not yours.
