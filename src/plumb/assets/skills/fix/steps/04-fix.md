## Step 4 — Fix at the cause

The smallest change at the line you identified in step 2. Not the smallest change
that makes the test green — those are different, and the gap between them is where
symptom patches live.

### Symptom patches are forbidden

A symptom patch makes the test pass without addressing why the value was wrong:

| Patch | What it actually does |
|---|---|
| `if filename == "": filename = original` | papers over whatever emptied it |
| `try: ... except: pass` | hides the error, keeps the cause |
| `retry(5)` on a call that fails deterministically | fails five times instead of once |
| Special-casing the input from the bug report | fixes one input, leaves the class |

The test for whether you are patching a symptom: **can you explain why the value
was wrong before your change?** If not, you are treating the symptom.

Sometimes a real fix is genuinely out of scope right now. That is fine — but then
say so explicitly, and mark it: a stated stopgap is a decision, an unstated one is
a lie in the codebase.

### Check your own diff

Before running anything, read the diff and confirm all five:

1. The file from step 2 is in it.
2. Nothing unrelated is in it — no drive-by renames, no reformatting.
3. It is small. A local defect that needs 200 lines was not a local defect; go back
   to the bail-out list in the body.
4. `rg 'FIX-TRACE'` returns nothing.
5. No test was weakened, skipped or deleted to make things green.

Point 5 has its own gravity. If an existing test now fails, that is information —
either your fix is wrong, or that test encoded the bug. Work out which and say so.
Never adjust a test to fit a fix without stating that is what you did and why.

### Then run

1. The reproducing test — must pass.
2. The rest of that test module — must pass.
3. The full suite — must pass. If something unrelated broke, you have found a
   second thing; do not bundle it silently.
