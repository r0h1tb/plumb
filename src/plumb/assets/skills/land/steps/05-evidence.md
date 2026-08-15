## Step 5 — The evidence ledger

The ledger is what separates a finished run from a stopped one. It is a table in
the buildout, appended to as you work, and every verdict cites it.

### 5.1 Format

```markdown
| ID | What | Result |
|---|---|---|
| E1 | `pytest -q tests/search/` | 214 passed, 0 failed (12.4s) |
| E2 | `hey -n 500 -c 20 localhost:8000/search` → p95 | 186ms cold, 41ms warm |
| E3 | `rg -c 'SELECT' logs/query.log` after 1 list request | 22 — N+1 confirmed |
| E4 | Read `api/routes.py:88` | endpoint already normalises the payload |
| E5 | Chrome: /signup, fresh profile, no autofill | completed in 4 steps, no back-nav |
```

Three columns, no more. **What** is reproducible — a command someone else could
run, a file and line someone else could open, a page and the conditions under which
you looked at it. **Result** is what actually came back, including the number.

### 5.2 What counts

| Counts | Does not count |
|---|---|
| A command and its real output | "the tests should pass" |
| A file and line you actually read | "the code appears to handle this" |
| A measurement with its conditions | a measurement with no conditions |
| A page you loaded and what was on it | what the component is supposed to render |
| A failure you reproduced | a failure you reasoned about |

The test is: **could someone else re-run this and get the same answer?** If not, it
is a claim.

### 5.3 Conditions are part of the evidence

`p95 = 41ms` is not evidence. `p95 = 41ms, warm cache, 500 requests, 20 concurrent,
local` is. Half of all misleading performance results come from omitted conditions,
and the omission is almost never deliberate — it just did not seem worth writing.
Write it.

### 5.4 Negative evidence is evidence

Record what you tried that did *not* work, especially in the falsification pass.
`E8: tried 10k-row payload → 1.2s, exceeds budget` is exactly as valuable as a
green result, and it is the row that stops the next person repeating your attempt.

### 5.5 Don't fabricate, don't launder

Two failure modes, both fatal to the point of the ledger:

- **Fabrication** — writing a row for a command you did not run. If you did not run
  it, there is no row, and the criterion it would have settled is a FAIL.
- **Laundering** — running a narrower thing than the row implies. `pytest -q` in the
  row when you ran `pytest tests/one_file.py` is a false row. Write what you ran.

If you notice mid-run that an earlier row overstates what you did, correct it in
place and note the correction. That is cheap now and expensive later.
