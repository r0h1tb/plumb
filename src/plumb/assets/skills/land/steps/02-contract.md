## Step 2 — Lock the contract

The contract is: acceptance criteria, a task list, and a budget. Write it to the
buildout before touching any code. Once written, criteria change only through an
explicit amendment logged in the round log.

### 2.1 Acceptance criteria

Between **three and six**. Each one is a single sentence and must satisfy all four:

- **Falsifiable** — there is an outcome that would clearly fail it.
- **Decidable from the artefact** — someone who did not watch you work could rule it.
- **Settleable in this run** — not "users report higher satisfaction" unless you can
  actually measure that today.
- **Independent** — two criteria that always pass or fail together are one criterion.

Mark exactly one as **`[oracle]`** — the observable from step 1.

> **The falsifiability test.** For each criterion, write the sentence that would
> make it fail. If you cannot, the criterion is a mood, not a criterion. Rewrite it.
>
> - ✅ "Cold-start p95 over 500 requests is under 200ms" → fails at 201ms.
> - ❌ "Performance is good" → fails when? You will decide by feel, and you will
>   decide in favour of the thing you just built.

Criteria are the contract. Tasks are disposable.

### 2.2 Tasks

Three to seven. Each is a title and one line of objective — **no file lists, no
per-task definition of done.** That detail is the planning `/plan` exists to do,
and doing it here would freeze a plan you are about to learn is wrong.

Size each as the largest slice you could finish and check in one go. Small is not
the target; *checkable* is.

Expect this list to change. Adding, splitting and dropping tasks mid-round is
normal and is what makes this workflow different from `/plan` — every change gets
one line in the round log saying what you learned that caused it.

### 2.3 Budget

Declare it now, in the buildout:

- **Rounds:** default **3**, plus one automatic extension if — and only if — the
  final round closed at least one criterion. Grinding gets no extension.
- **Verification depth:** what the final pass will actually run (see step 6).

The budget is a commitment to the user about when you will stop. Announce a
deviation; do not slide past it.

### 2.4 Review the contract before you use it

Read the criteria back as if someone else wrote them and you have to rule them
without having seen the work. For each, answer in one line:

1. What evidence would settle this?
2. Could I produce that evidence today?
3. Would a reasonable person disagree with my verdict?

A criterion that fails question 3 is not yet a criterion. Fix it now — this is the
last moment before it starts governing the run, and unlike `/plan` there is no
approval gate where a human catches it for you.

### 2.5 Write the buildout

Create `docs/builds/YYYY-MM-DD-<slug>.md`:

```markdown
# <goal in one sentence>

- **Type:** Build
- **Status:** IN PROGRESS
- **Oracle:** <the observable>
- **Misfire:** <how this could pass and still be wrong>
- **Budget:** 3 rounds (+1 conditional)
- **Reference:** <what you compared against, or "none">

## Acceptance criteria
| # | Criterion | Verdict | Evidence |
|---|---|---|---|
| C1 | … `[oracle]` | — | — |
| C2 | … | — | — |

## Tasks
- [ ] T1 — <title>: <objective>
- [ ] T2 — …

## Evidence ledger
| ID | What | Result |
|---|---|---|

## Round log
```

Tell the user the goal, the oracle, the criteria and the budget in a short message.
Then start round 1 without waiting — there is no approval gate here. That is the
trade this workflow makes: no sign-off, so the contract has to be right.
