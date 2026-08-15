---
title: Debugging
when: tracking down why something behaves unexpectedly
---

# Debugging

## Reproduce before you theorise

A theory formed before you have seen the failure is a guess you will then defend.
Make it happen first — same input, same environment, same conditions — and write
down what "wrong" concretely looks like.

If you cannot reproduce it, say so and ask for what is missing. Do not fix a bug
you have not observed.

## Find where it first becomes wrong

The line where the problem is *visible* is rarely the line where it *starts*. Work
backwards along the path the data took, asking at each hop: was it already wrong
when it arrived?

- Wrong on arrival → keep going upstream.
- Correct in, wrong out → you are standing on it.

Stopping at the first suspicious line is how symptom patches get written.

## Bisect when the trail is cold

`git bisect` beats reading when the code used to work. Ten minutes of bisecting
beats two hours of theorising, and it produces a commit rather than a hunch.

Same principle without git: delete half the input, half the config, half the
pipeline. Binary search is faster than inspection almost every time.

## Mark temporary instrumentation

```python
print(f"TRACE parsed={value!r}")  # TRACE remove before commit
```

A consistent marker means `rg TRACE` before you commit is a check you will actually
run — instead of finding one in production three weeks later.

## Explain the mechanism before you fix

Say it in one sentence: *`file:line` does X, which means Y, which is why `<exact
symptom>`.*

If the middle needs hand-waving, you have found a problem but likely not the one you
are chasing. Keep going — a fix built on a plausible-but-wrong mechanism usually
works by accident and breaks later.

## When you are stuck

Say so, and say where. "I traced it to the serialiser, but the value is already
empty when it arrives and I can't find who empties it — here's what I ruled out"
is a genuinely useful message. Twenty more minutes of quiet flailing is not.
