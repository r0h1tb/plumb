# /distill — turn what you just learned into a skill

```
find what's worth keeping ──► shape it ──► test that it triggers
```

The expensive part of most sessions is not the typing. It is working out *how* —
which of four approaches survives contact with this codebase, which flag matters,
which order the steps have to go in. That knowledge evaporates when the session
ends. This keeps it.

## The one idea

**A skill earns its place by saving rediscovery, not by describing something.**

Before writing anything, answer: *what did this session figure out that the next one
would otherwise have to figure out again?* If the answer is "nothing — it just did
the work", there is no skill here. Say so and stop. A directory of skills nobody
needed is a tax on every future turn, because their descriptions load every time.

## Where skills go

| Scope | Location | For |
|---|---|---|
| Project | `.claude/skills/<name>/` | Anything referencing this repo's paths, services or conventions |
| Global | `~/.claude/skills/<name>/` | Genuinely portable workflows |

Default to project. A skill that mentions your repo's directory layout is not
global, however useful it feels right now.

## Fragment-authored, if Plumb is available

If the project uses Plumb, author the skill as fragments — `skill.json`, `body.md`,
`steps/` — and compile with `plumb build`. Diffs stay readable and steps can be
replaced without forking. Otherwise write a single `SKILL.md`; the content matters
more than the packaging.
