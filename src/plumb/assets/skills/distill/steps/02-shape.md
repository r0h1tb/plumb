## Step 2 — Shape it

### 2.1 The description is the whole ballgame

Frontmatter loads on every turn; the body loads only when Claude decides this skill
is relevant. That decision is made **from the description alone**. A perfect skill
with a vague description never runs.

Three parts, in this order:

1. **What it does** — a verb phrase, concrete.
2. **When to use it** — the trigger, in the words a user would actually type.
3. **When not to** — the neighbouring case, and what owns it instead.

```
Deploy this service in the correct order — migrations, cache flush, rolling
restart — because doing it out of order leaves workers on a stale schema. Use when
the user says deploy, ship, or release this service. Not for the frontend, which
deploys independently via Vercel.
```

Compare: *"Helps with deployment."* — which triggers on nothing and tells the model
nothing.

**Include the words users say.** If people on this team say "ship it", that phrase
belongs in the description. Trigger matching works on their vocabulary, not yours.

### 2.2 Write instructions, not documentation

A skill is read by an agent about to act, not by a person deciding whether to care.

| Don't | Do |
|---|---|
| "This skill helps you deploy safely." | "Run `make migrate` and wait for it to exit 0." |
| "It is important to flush the cache." | "Flush the cache: `redis-cli FLUSHDB`. Skipping this serves stale templates." |
| "Various options are available." | "Use `--strategy=rolling`. `--strategy=recreate` drops connections." |

Every instruction that could go wrong gets its consequence attached. "Skipping this
serves stale templates" is what makes the step survive a hurry.

### 2.3 Include the failure modes

The most valuable section in most skills is the one about what goes wrong:

```markdown
## When it fails

**Migration times out.** The lock is held by a long read. Find it with
`SELECT * FROM pg_stat_activity WHERE state = 'active'`. Do not `kill -9` the
migration — it leaves a partial schema and `0031` is not re-runnable.

**Health check flaps for ~30s after restart.** Expected — the JIT warm-up. Only
investigate past 60 seconds.
```

That is knowledge nobody can derive from the code, which is precisely why it is
worth storing.

### 2.4 Keep it lean

One `SKILL.md` under roughly 500 lines, or fragments if it is genuinely bigger. Put
long references in `references/` and link them — they load only when followed.

Include a worked example if the format is easy to get wrong. Skip it if the
instructions are already unambiguous; a redundant example is context you paid for
twice.
