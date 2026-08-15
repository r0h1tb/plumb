## Step 4 — Judge

Once per round, at the end. You are ruling the criteria you wrote in step 2 against
the artefact as it exists right now.

### 4.1 Posture

Judging your own work has a known bias and naming it is most of the fix. You are
not looking for reasons to pass. You are looking for the evidence that settles it,
and reporting what you find.

Be **calibrated, not harsh.** A criterion that is genuinely met should pass on the
first ask. Inventing objections is as dishonest as waving things through.

### 4.2 Rules of judgement

1. **Pass or fail. Never partial.** "Mostly passing" is a fail with extra words.
   Split the criterion if it truly has two halves — but split it in the contract,
   with a logged amendment, not in the verdict.
2. **Insufficient evidence is a fail.** Not "unknown", not "probably". If you
   cannot cite a ledger row, it did not pass.
3. **Runtime claims need a running artefact.** A criterion about what happens when
   the code executes is ruled by executing it. Reading the diff and reasoning about
   what it would do is not a substitute — that is precisely where confident,
   wrong verdicts come from.
4. **The oracle is judged last, and alone.** Every other criterion can pass while
   the oracle fails; that combination is the single most common way a run is wrong.
   Rule it from its own evidence, never by inference from the others.

### 4.3 The falsification pass

Before writing `PASS`, spend one honest attempt trying to make the criterion fail.

- Performance criterion → try the cold path, the empty case, the large input.
- Behaviour criterion → try the input you did not design for.
- "It works" criterion → run it once more, from a clean state.

If you cannot break it, it passes, and you say what you tried. If you break it, it
fails — and you have just found the bug the pass would have shipped.

This costs one attempt per criterion and is the highest-value step in the workflow.

### 4.4 Check the misfire

Re-read the misfire from step 1. Ask directly: *did I just do that?*

If every criterion passed and the misfire is still live, the run has not succeeded —
it has produced exactly the failure you predicted. Say so, and turn it into the
next round's task.

### 4.5 Record the verdicts

Update the criteria table:

```markdown
| # | Criterion | Verdict | Evidence |
|---|---|---|---|
| C1 | p95 under 200ms cold `[oracle]` | PASS | E7, E9 |
| C2 | No N+1 on the list endpoint | FAIL | E4 — 22 queries for 20 rows |
```

Every verdict cites at least one ledger ID. A verdict with no citation is not a
verdict; go and get the evidence or mark it FAIL.

### 4.6 Decide what happens next

| Situation | Next |
|---|---|
| All criteria pass | Go to verification (step 6) |
| Some fail, budget remains | Failures become next round's tasks; return to step 3 |
| Budget exhausted | Hand back with the failures reported unresolved |
| A criterion is proven unachievable | Stop *that criterion*, not the run |

"Proven unachievable" is a high bar: two genuinely different approaches tried, and
a named blocker. It goes in the report as `BLOCKED` with the blocker stated — never
quietly downgraded to a pass.
