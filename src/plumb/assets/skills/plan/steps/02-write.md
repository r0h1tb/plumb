## Step 2 — Write the plan

Create `docs/plans/YYYY-MM-DD-<slug>.md`.

```markdown
# <what this builds, in one line>

- **Status:** PENDING APPROVAL
- **Scope:** <what is in>
- **Out of scope:** <what is deliberately not, and why>

## Approach
<Two or three paragraphs. What changes, where, and why this way rather than the
obvious alternative. Name the alternative and why it lost — that is the paragraph
the reviewer actually reads.>

## Tasks
- [ ] **T1 — <title>**
      Files: `path/to/a.py`, `path/to/b.py`
      Done when: <observable>
- [ ] **T2 — …**

## Definition of done
- <criterion the whole change is judged against>
- <…>

## Risks
| Risk | Mitigation |
|---|---|
| <what could go wrong> | <what you will do about it> |
```

### What makes a task good here

Unlike `/land`, tasks here **do** carry files and a done-condition — that detail is
what the user is approving. A task nobody can verify is not a task.

- **Ordered.** If T3 needs T1, they are in that order.
- **Independently checkable.** Each ends somewhere the suite is green.
- **Sized to be finished.** If you cannot describe the end state in one line, split it.
- **Six or fewer.** More than that usually means two plans.

### Out of scope earns its section

The most valuable line in most plans is the one saying what you are *not* doing.
It is where the reviewer catches a mismatch in expectations, and it costs one line.

### Check the plan before showing it

Read it as the person who has to approve it and does not have your context:

1. Could someone else execute this without asking you anything?
2. Does every task have a verifiable end?
3. Does the definition of done actually mean the original request is satisfied?
4. Is there a task here because it is needed, or because it was interesting?

Fix what fails before presenting. An approval gate only works if what passes
through it is worth approving.
