## Step 1 — Find what is worth keeping

### 1.1 If given a topic

Explore it first. You cannot write a useful skill about something you have not
read — the result is generic advice, which is exactly the thing that makes skill
directories worthless.

### 1.2 If given nothing, mine this session

Scan back through what happened and look for these specifically:

| Signal | Example |
|---|---|
| A wrong turn that cost time | "spent 20 minutes before finding the config is read at import time" |
| A non-obvious ordering | "migrations must run before the seed script, or the FK fails" |
| A flag or incantation that mattered | "`--no-cache` is required or the build silently uses stale assets" |
| A decision with a reason | "chose polling over webhooks — the vendor's retry is unreliable" |
| A repeated sequence | the same four commands, three times |

Then apply the test: **would knowing this at the start have changed how the session
went?** If yes, it is worth keeping. If no, leave it.

### 1.3 Check for duplicates before writing

Search `.claude/skills/` and `~/.claude/skills/` for something that already covers
this. Two overlapping skills is worse than one imperfect one — Claude has to choose
between them from descriptions alone, and it will sometimes choose wrong.

If one exists and is close, **improve it instead**. That is usually the right answer
and it is the one people skip.

### 1.4 Say what you propose, before writing it

> Worth keeping from this session: the deploy sequence. The ordering isn't
> guessable — migrations, then cache flush, then the rolling restart — and doing it
> wrong leaves the workers on a stale schema for ~40 seconds.
>
> Not worth keeping: the actual bug fix. It was specific to that one handler.
>
> Write it as `.claude/skills/deploy-sequence/`?

One line of agreement here prevents writing a skill nobody wanted.
