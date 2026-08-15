## Step 3 — Approval gate

**Stop here.** Present the plan and wait for an answer.

### How to present it

Short message, the plan file does the detail:

> Plan written to `docs/plans/2026-08-15-bearer-auth.md` — 4 tasks.
>
> The change is in `middleware/session.py`, which currently assumes a cookie.
> I've kept the cookie path working so existing web sessions don't break.
>
> Out of scope: token refresh, which needs its own decision on lifetime.
>
> Approve, or tell me what to change?

Then stop. Do not begin task one. Do not create files "to save time". An
unapproved plan that has already been half-built is not a plan.

### What the answers mean

| They say | You do |
|---|---|
| "Looks good" / "go" | Set `Status: APPROVED`, begin |
| A specific change | Amend the file, show what changed, ask again |
| A question | Answer it, do not treat the question as approval |
| Nothing yet | Wait. Silence is not approval |

### If they change it substantially

Rewrite the plan rather than patching a paragraph. A plan that has been amended
four times reads like sediment and nobody can tell which parts are current. Rewrite
it, and note in one line what changed since the last version.

### Once approved

Set `Status: APPROVED` in the file. That line is what step 5 checks, and what tells
a resumed session that the gate was cleared.
