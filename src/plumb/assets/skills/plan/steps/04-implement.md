## Step 4 — Implement, one task at a time

### The loop

For each task, in order:

1. **Test first.** Write the test that fails because the task is not done. Run it.
   Watch it fail for the right reason.
2. **Make it pass.** The simplest thing that works.
3. **Tidy.** Only now, and only what the change made untidy. Refactoring unrelated
   code mid-task turns a reviewable diff into an unreviewable one.
4. **Run the full suite.** Not just your test. A task ends with a green tree or it
   does not end.
5. **Tick the box** in the plan file and move on.

Do not start T3 while T2 is red. The plan's value is that its order was agreed;
running it out of order is running a different plan.

### When the plan turns out to be wrong

It will, sometimes — that is what implementation teaches you. The response is not to
silently do something else.

**Small deviation** — a file you did not list, a helper you did not foresee: do it,
note it in the plan under the task, keep going.

**Real deviation** — the approach does not work, a task is unnecessary, a new task
is required: **stop and say so.**

> T2 assumed the session middleware could read the token, but it runs before the
> body is parsed, so the token isn't available yet. Two options:
> (a) move token extraction into the router — smaller, slightly duplicated;
> (b) reorder the middleware stack — cleaner, touches every request path.
> I'd take (a). Which?

The approval you got was for the plan as written. A materially different plan needs
a new answer — and asking costs a minute, while not asking costs the whole change.

### Commit per task

One commit per completed task, message naming the task. `git bisect` then lands on
a single task rather than the whole feature, and the plan file and the history tell
the same story.
