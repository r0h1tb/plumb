## Step 3 — Test that it triggers

An untested skill is a guess. Two checks, both cheap.

### 3.1 The trigger table

Write down what *should* and *should not* load it, using realistic phrasings:

| Prompt | Should load? |
|---|---|
| "deploy the api" | ✅ |
| "ship this to prod" | ✅ |
| "release v2.3" | ✅ |
| "deploy the frontend" | ❌ — Vercel, different path |
| "why did the deploy fail last night?" | ❌ — that is debugging, not deploying |

The ❌ rows matter as much as the ✅ ones. A skill that loads on every mention of
its topic burns context on turns where it is irrelevant.

Now read your description as if you were choosing. Does each row come out right? If
a ✅ row would not trigger, the description is missing that user's vocabulary. If a
❌ row would, it is too broad — add the exclusion.

### 3.2 Actually run it

Start a fresh session or subagent, give it one of the ✅ prompts, and watch:

- Did the skill load?
- Did the agent follow the steps, or improvise around them?
- Where did it hesitate, or ask something the skill should have answered?

Improvisation is the useful signal. It means an instruction was ambiguous enough
that the model preferred its own judgement — fix that line.

### 3.3 Iterate on the symptom

| Symptom | Cause | Fix |
|---|---|---|
| Never loads | Description missing the user's words | Add real phrasings |
| Loads too often | Description too broad | Add "Not for …" |
| Loads but is ignored | Reads as documentation | Rewrite as imperatives |
| Steps done out of order | Order implied, not stated | Number them, state the dependency |
| Agent asks something the skill covers | Buried or ambiguous | Move it up, make it concrete |

### 3.4 Report

```markdown
**Created** `.claude/skills/deploy-sequence/` — project scope.

**Captures:** the ordering (migrate → flush → rolling restart) and the two failure
modes that cost us time today.

**Triggers on:** deploy / ship / release + this service. Excluded: frontend deploys,
and post-mortem questions about past deploys.

**Tested:** loaded on "ship the api to prod"; correctly did not load on "deploy the
frontend".

Next time you deploy, check whether it actually helped — a skill that does not earn
its keep should be deleted, not tolerated.
```
