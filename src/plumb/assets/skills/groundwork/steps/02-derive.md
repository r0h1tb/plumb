## Step 2 — Derive the conventions

You have read the code. Now work out which patterns are real.

### 2.1 The three-instance rule

A pattern seen **once** is an example. Seen **twice**, a coincidence. Seen **three
times in files different people touched**, it is a convention — write it down.

Below that bar, do not generalise. A rule invented from one file will be confidently
wrong, and confidently wrong is worse than absent because nobody re-checks it.

### 2.2 Look for the load-bearing ones

The rules worth writing tend to answer questions that cost real time:

- **Where does a new X go?** New endpoint, new model, new test, new migration.
- **Which of these two ways is current?** Almost every codebase has an old way and
  a new way; knowing which is which is worth more than any style rule.
- **What will the reviewer reject?** Missing error wrapping, a direct DB call from
  a handler, a raw string where there is an enum.
- **What looks wrong but is deliberate?** The weird import order, the vendored
  package, the file everyone is scared of. Say why, if you can tell.
- **What is genuinely off-limits?** Generated files, vendored code, that migration.

### 2.3 Note the contradictions — do not resolve them

When a project does the same thing two ways, say so plainly:

> Error handling is split: `internal/api/` wraps with `%w`, `internal/worker/`
> returns bare errors. The API pattern is newer (all 2026 commits) and is probably
> the intended direction, but nothing enforces it.

Do not pick a winner and write it as *the* rule. That fabricates a decision nobody
made, and the next person inherits your guess as if it were policy.

### 2.4 Say what you could not determine

An honest gap is more useful than a confident invention:

> No consistent convention for background jobs — three files, three approaches,
> nothing shared. Worth deciding, but I can't infer it.
