## Step 1 — Explore, then ask

### 1.1 Read before you ask

Questions you could have answered by reading are expensive: they cost the user
attention and signal that you did not look. Before asking anything, find out:

- Where does this behaviour live today? Name files.
- What already solves a similar problem here? Match it rather than inventing a
  second pattern.
- What are the project's conventions — test layout, error handling, naming?
- What depends on the thing you are about to change?

Read the actual files. A grep hit is a pointer, not an answer.

### 1.2 Then ask what you genuinely cannot know

Only questions whose answers change the plan:

- **Scope edges** — "Does this cover existing rows, or only new ones?"
- **Behaviour under stress** — "What should happen when the upstream is down?"
- **Constraints you cannot see** — deadlines, compatibility, other teams.
- **Choices with no local right answer** — "Soft delete or hard delete?"

Ask them together, not one at a time. Offer your recommendation with each: a
question with a default is much cheaper to answer than an open one.

Never ask: what the code already says, what convention already answers, or whether
they want it to work well.

### 1.3 Say what you found

Two or three lines before the plan, so the user can correct a wrong premise before
it becomes twelve tasks:

> Auth currently goes through `middleware/session.py`, which assumes a cookie. The
> mobile client sends a bearer token, so that assumption is the thing to change —
> not the login handler I initially expected.
