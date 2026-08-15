## Step 2 — Locate the root cause

You are looking for a `file:line` where the wrong thing first becomes true — not
the line where it becomes visible. Those are usually far apart, and the distance
between them is where symptom patches get written.

### Trace, don't guess

Work backwards from the symptom along the path the data actually took. For each
hop, answer: *was the value already wrong when it arrived here?*

- Wrong on arrival → keep going upstream.
- Correct on arrival, wrong on exit → **you are standing on it.**

### When the trail goes cold

For UI, async and race bugs, reading is often not enough — add temporary logging at
the boundaries where you lose sight of the value. Mark every line you add:

```python
print(f"FIX-TRACE upload.filename={filename!r}")  # FIX-TRACE remove before commit
```

The marker is not decoration. It is how you find every one of them in step 4, and
`rg FIX-TRACE` returning nothing is a check you will actually run.

### State your confidence

Before writing any code, say one of these out loud:

| Confidence | Means | Then |
|---|---|---|
| **High** | I can point at the line and explain why it produces exactly this symptom | Proceed |
| **Medium** | I have a strong candidate and a mechanism, some steps inferred | Proceed, say what is inferred |
| **Low** | I have a suspicion | **Do not proceed.** Keep tracing, or say you are stuck |

Low confidence that proceeds anyway is how a codebase acquires a second bug beside
the first. If you are stuck, say where the trail went cold and what you tried —
that is genuinely useful, and it is honest.

### The explanation test

Say the cause in one sentence, of the form:

> `<file>:<line>` does `<X>`, which means `<Y>`, which is why `<the exact symptom>`.

If you cannot fill in the middle without hand-waving, you have found *a* problem
but probably not *the* problem. Keep going.
