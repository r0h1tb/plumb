# /fix — root-cause a bug and prove it gone

```
reproduce ──► locate ──► RED ──► fix ──► prove on the real path
```

Five steps, no plan file, no approval gate. This lane is for a defect with a
findable cause: something worked, now it does not, and the trail leads somewhere
specific.

## The one idea

**A passing unit test is not proof that a bug is fixed.** It is proof that the test
you just wrote passes. The proof is running the thing the user ran, the way they
ran it, and watching the original symptom fail to appear.

Unit test first, because it pins the behaviour and stops the bug coming back.
Real-path check second, because that is the actual claim.

## Bail out early, and say so

Stop and hand over to `/plan` the moment any of these is true:

- the cause spans three or more components,
- fixing it properly means changing a contract other code depends on,
- two attempts have failed,
- the "bug" turns out to be a feature that was never built.

Say it plainly and stop:

> This isn't a local defect — the cause is spread across the queue consumer, the
> serialiser and the retry policy, and fixing it means changing the message
> envelope. That needs a plan you approve. Re-run as `/plan` and I'll work it up.

Bailing out is a successful outcome for this skill. Grinding a structural problem
through a lane built for local ones is not.
