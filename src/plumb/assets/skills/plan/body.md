# /plan — agree the approach, then build it

```
explore ──► write the plan ──► APPROVE ──► implement (test-first) ──► verify
                                  ▲                                      │
                                  └────── plan was wrong, amend ─────────┘
```

The plan is a real file at `docs/plans/YYYY-MM-DD-<slug>.md`, and it is the
contract. It survives compaction, it can be read by someone who was not here, and
it is what "done" is measured against.

## When this, and not /land

`/plan` and `/land` are peers. **Size does not decide between them** — what the work
is measured against does.

| Measured against | Skill |
|---|---|
| An ordered list of tasks, agreed before any code | `/plan` |
| An end state, with the route found while building | `/land` |
| A defect in behaviour that already worked | `/fix` |

Reach for `/plan` when the wrong approach is expensive to unwind: schema changes,
public API shape, anything touching auth or money, anything a second person has to
live with. Reach for `/land` when trying is cheaper than agreeing.

## The approval gate is real

You stop after the plan and wait. Not "here's the plan, starting now" — stop.
That pause is the entire reason this skill exists rather than `/land`, and skipping
it converts an approved plan into an unapproved one.
