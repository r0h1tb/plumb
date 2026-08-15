## Step 1 — Reproduce it

You cannot fix what you have not seen. Before reading any code, make the bug
happen.

### What you need

1. **The exact input.** Not "a large file" — the file, or one you constructed to
   the same spec, with the size written down.
2. **The exact symptom.** The error text, the wrong value, the missing element. Copy
   it verbatim; do not paraphrase an error message.
3. **The conditions.** Environment, branch, whether state was fresh or accumulated.

Record all three. They become the reproduction case and, later, the test.

### If you cannot reproduce it

Say so before doing anything else, and ask for what you are missing — the input,
the environment, the exact steps. Guessing at a bug you have not observed produces
a change that fixes nothing and a report that claims otherwise.

Two exceptions worth trying first:

- **Non-determinism.** Run it several times. An intermittent bug that reproduces
  one time in five is reproduced.
- **State.** Many bugs need accumulated state. Try a second run against the
  database, cache or directory the first run left behind.

### Establish the "before"

Capture what wrong looks like, concretely, as your first ledger row:

```
E1: POST /upload with 12MB.pdf → 200, filename stored as "" (expected "12MB.pdf")
```

This is what you will compare against at the end. Without it, "fixed" is a feeling.
