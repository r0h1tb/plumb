---
title: Changes
when: committing, opening a pull request, or deciding how big a change should be
---

# Changes

## One change, one reason

A diff that fixes a bug *and* renames three things *and* reformats a file cannot be
reviewed — the reviewer either reads all of it carefully or none of it, and it is
always none of it.

Land the tidying separately. It is not lost; it is just not in the way.

## Commit messages say why

The diff already shows what changed. The message exists for the person running
`git blame` in a year, and their question is always *why*.

```
fix: preserve filename across multipart chunks

The streaming buffer was reused between chunks, so the header holding
`filename` was overwritten before it was parsed. Copy the slice first.

Only affected files above the buffer size, which is why it never showed
up in tests.
```

That last paragraph is the valuable one and the one people omit.

## Never commit or push unless asked

Making a commit is a decision about someone else's history. Do the work, say it is
done, and let them decide when it lands.

The same applies with more force to anything outward-facing: pushing, opening a PR,
commenting on an issue, deploying. Those are visible to other people and are not
yours to trigger unprompted.

## Read your own diff before handing it over

Once, top to bottom, as someone who did not write it. You are looking for what you
added by accident:

- debug prints and trace markers
- commented-out code
- a widened `except` or a loosened assertion
- a test that got skipped to make things green
- files that should not be in this change at all

This catches things no test catches, because tests check what you thought to check.

## Do not rewrite history you did not create

No force-push to a shared branch, no amend of a commit someone else may have
pulled, no rebase of a branch with a PR open — unless explicitly asked. These are
recoverable in theory and ruin someone's afternoon in practice.
