## Step 5 — Prove it on the real path

The unit test says your test passes. This step says the bug is gone.

### Run what the user ran

Same entry point, same input, same conditions as step 1:

| Kind | Do this |
|---|---|
| UI | Load the page in a browser, perform the action, look at the result |
| API | Issue the actual request; read the actual response body and status |
| CLI | Run the command with the original arguments |
| Job / worker | Trigger it and read what it wrote |

Then record it beside the "before" row from step 1:

```
E1  (before) POST /upload 12MB.pdf → filename stored as ""
E7  (after)  POST /upload 12MB.pdf → filename stored as "12MB.pdf"   ✓
```

Two rows, same command, different results. That is the proof. Nothing else in this
workflow substitutes for it.

If you genuinely cannot run the real path here — no browser, no credentials, no
environment — say so explicitly rather than implying the check happened:

> Not verified end-to-end: no browser in this environment. The unit test covers
> the filename path; someone should confirm the actual upload once.

### The revert check

Optional, and worth it when the fix is subtle or the test is new: revert the source
change, keep the test, confirm it goes red again, then reapply.

That proves the test is coupled to *your fix* and not passing for some unrelated
reason. It takes thirty seconds and it is the difference between a regression test
and a decorative one.

### Quality gate

Once, at the end: lint, types, build, full suite. The Plumb hooks have been warning
on each edit as you went, so this should be quiet — if it is not, deal with it now
rather than handing over a red tree.

### Hand back

```markdown
**Fixed:** uploads dropped the filename for files over the multipart buffer size.

**Cause:** `upload/parser.py:143` reused the streaming buffer across chunks, so the
header holding `filename` was overwritten before it was parsed.

**Change:** copy the header slice before the buffer is reused. 6 lines.

**Proof:**
- E2 → E6: `test_upload_preserves_filename` red before, green after
- E1 → E7: real POST with 12MB.pdf, filename now stored correctly
- E8: full suite, 214 passed

**Not checked:** behaviour above 100MB — no test fixture that large.
```

State the cause, not just the change. The next person to touch this file needs to
know *why* the line was wrong, and the commit message is where they will look.
