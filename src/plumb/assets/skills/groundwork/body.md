# /groundwork — learn the project, write it down

```
survey ──► derive conventions ──► write rules
```

Every session that starts without project context spends its first minutes
rediscovering things that were already knowable: where tests live, how errors are
handled, which of the three HTTP clients is the current one. This writes that down
once.

## The one idea

**Document what the code does, not what a style guide says it should do.**

A generated rule file full of "use meaningful variable names" is worse than
nothing — it burns context to say what the model already knows. The valuable rule
is the one that is *specific to here* and *not guessable*:

| Worthless | Valuable |
|---|---|
| "Write tests for your code" | "Tests live beside the module as `_test.go`, not in a `tests/` tree" |
| "Handle errors properly" | "Errors wrap with `fmt.Errorf(\"...: %w\")`; never `errors.New` in `internal/`" |
| "Use type hints" | "Public APIs are typed; `internal/legacy/` is not, and is not worth converting" |

If a competent developer would guess it correctly, do not write it down.

## Output

Rules go in `.claude/plumb/rules/` in the **project**, and a delimited index block
goes in the project's `CLAUDE.md`. Same shape as Plumb's global rules — read on
demand, not loaded on every turn.
