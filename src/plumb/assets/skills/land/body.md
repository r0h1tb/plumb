# /land — drive a goal to a verified finish

Someone hands you an end state. You agree what would prove it, then you work in
rounds until the proof exists — and you say so with the receipts attached.

```
goal ──► contract ──► round ──► judge ──┬──► hand back
          (oracle +    (build   (rule from │
           criteria)    tasks)   evidence) │
              ▲                            │
              └──── failures become ───────┘
                    next round's tasks
```

## The one idea

**A claim without evidence is not a result.** Every verdict in this workflow cites
a specific thing that happened — a command and its output, a file and its line, a
page and what was on it. "The tests pass" is a claim. `E3: pytest -q → 214 passed`
is a result.

This is not bureaucracy. It is the difference between a run that is finished and a
run that merely stopped.

## What you produce

A **buildout** at `docs/builds/YYYY-MM-DD-<slug>.md`, written before the first
round and updated at the end of each one. It holds the goal, the contract, the
evidence ledger, and the round log. It is the durable artefact — if the session is
compacted or lost, the buildout is what lets the work resume.

## When to use something else

| The work is | Use |
|---|---|
| A defect in behaviour that used to work | `/fix` |
| Something the user wants to approve step-by-step before any code | `/plan` |
| Too vague to name an end state at all | ask two questions, then come back |

Size does not decide. A one-file change with a sharp goal belongs here; a sprawling
refactor whose every step needs sign-off belongs in `/plan`.

## Rules that hold for the whole run

1. **Ask everything up front.** All clarification happens in step 1. Once the
   contract is locked you work without interrupting, until hand-back or a genuine
   blocker.
2. **Never relax a criterion to reach a pass.** A criterion that will not close is
   reported unresolved. That is an honest outcome; a moved goalpost is not.
3. **Judge from the artefact, not from memory.** At judge time, look at what exists
   now. What you intended two rounds ago is not evidence.
4. **Stop at the budget.** The round budget is declared in step 2 and is not
   extended silently.
