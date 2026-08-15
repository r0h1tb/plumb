## Step 3 — Round

A round is: work every open task, then judge once. Not judge-per-task — the
criteria describe the whole, and ruling them against a half-built artefact wastes
the judgement and teaches you nothing.

### 3.1 Fold in steering

Before starting a round, re-read the buildout. If the user annotated it or left
new instructions, fold them in **now**, at the top of the round, and log what
changed. This is the one legitimate way a criterion changes mid-run.

### 3.2 Work the tasks

Sequentially, in one thread.

**Do not spawn subagents for building or judging.** A subagent starts with none of
the context this thread already holds, re-derives it at your expense, and hands
back a summary you then have to trust. The exception is genuine read-only fan-out —
searching many files for a pattern where you only need the conclusion.

**Code tasks are written test-first.** Write the failing test, watch it fail for the
right reason, make it pass, then tidy. A test written after the code passes tells
you the code does what it does.

**Non-code tasks** — prose, config, design — have no test, so they need their own
check: state before you start what you will look at afterwards to know the task
landed.

### 3.3 Amend the task list as you learn

Adding, splitting, dropping — all fine, all logged:

```
+ T8  split from T3 — auth refresh needs its own migration
- T5  dropped — the endpoint already handles this, verified at api/routes.py:88
```

One line each. The log is how the user reconstructs your reasoning without having
watched.

### 3.4 Record evidence as you go, not afterwards

Every time you run something that could settle a criterion, add a ledger row
immediately (step 5 defines the format). Reconstructing evidence at judge time
means writing down what you remember, which is how a run passes on vibes.

### 3.5 Close the round

A round ends when every open task is done or explicitly dropped. Then judge —
always, even if you are certain nothing changed. Especially then.

### 3.6 The decay rule

**If a criterion has not moved in two consecutive rounds, stop working it and say
why.** It is one of three things, and each has a different answer:

| Cause | Answer |
|---|---|
| The criterion is wrong | Amend it, log the amendment and the reason |
| You are blocked | Name the blocker; report it unresolved |
| Your approach is wrong | Change approach — do not repeat it harder |

Grinding a stuck criterion is the most expensive failure mode in this workflow.
Two rounds of no movement is the signal; act on it.
