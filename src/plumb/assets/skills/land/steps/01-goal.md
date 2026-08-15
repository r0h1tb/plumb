## Step 1 — Goal, oracle, misfire

This is the only step that asks the user anything. Everything after it runs
uninterrupted, so the questions here have to earn that silence.

### 1.1 State the goal in one sentence

Write the end state, not the activity. "Search returns results in under 200ms at
p95" is a goal. "Optimise the search code" is a task list wearing a goal's clothes.

Reflect it back to the user in your own words before going further. If your
restatement surprises them, you have just saved the entire run.

### 1.2 Find the oracle

**The oracle is the single observable that, if true, means the goal is really met —
and if false, means it is not, no matter what else passed.**

Every goal has one. Finding it is the actual work of this step.

| Goal | Oracle |
|---|---|
| "Search feels instant" | p95 latency on the real index, measured, under 200ms |
| "The onboarding isn't confusing" | a first-time user completes signup without backtracking |
| "Stop the nightly job failing" | three consecutive nightly runs green, with no retry |
| "The API is documented" | someone unfamiliar makes a successful call using only the docs |
| "Checkout never mis-rounds a cent" | 20k generated baskets agree exactly with decimal arithmetic |

Notice what these have in common: each is a **thing that happens in the world**, not
a thing you decide. `git diff` is never an oracle. Neither is "the code looks
right" or "I implemented the feature" — those are inputs to a verdict, not the
verdict.

**"The tests pass" needs care, because it is sometimes exactly right.** The
existing suite passing is *never* an oracle: it passed before you started, so it
cannot distinguish done from not-done. But when the goal is correctness, the
oracle often *is* a test — one you write specifically to falsify the goal, over
inputs nobody hand-picked. The last row above is that case: the unit tests passed
the whole time and never had a chance of catching a one-cent drift, while a
property test over generated baskets settles it in seconds.

The distinction is not "test versus not-test". It is whether the thing you are
measuring **could have come out the other way**. A suite that was already green
could not. A property test over inputs you did not choose could.

**If you cannot name an oracle, do not start.** Say so plainly:

> I can build toward this, but I can't tell you when it's done — I don't have an
> observable that would prove it. Here are two candidates: (a) …, (b) …. Which is
> closer to what you'd accept, or is there a third?

A goal with no oracle is a goal where "finished" means "the agent got tired".

### 1.3 Name the misfire

**The misfire is how this run could satisfy every criterion and still be wrong.**

Write one sentence. Examples:

- "Latency passes because I measured against a warm cache and an empty index."
- "Signup completes because I tested it myself, already knowing where the button is."
- "The job goes green because I widened the retry window, not because I fixed it."

Naming the misfire up front is what stops you walking into it later. At judge time,
you will check it explicitly.

### 1.4 Ask, proportionally

A sharp goal with a clear oracle needs no questions — say what you assumed and move
on. A vague one needs interrogation, but bounded: **at most three rounds of
questions**, and each round must first tell the user what you already understood
and what specifically is still blocking you.

Never ask a question whose answer would not change what you build.

Stop asking when all three are true:

- you can name the oracle,
- you know what evidence would settle each criterion,
- you can name the misfire.

If the user declines to answer, or asked for no questions, proceed on a stated
assumption and record it in the buildout. An assumption written down is
recoverable; an assumption in your head is not.

### 1.5 Get the reference — once, and only if one exists

Some goals are defined against something: a competitor's page, the screen before
the migration, a colleague's implementation. If so, look at it **now**, before you
build anything, and record what specifically you are matching.

Do this once. Fetching it again in round three lets the comparison drift toward
whatever you have already made, which is exactly backwards.

Most goals have no reference. That is fine — the criteria carry the standard
alone. Do not invent one.
