---
title: Testing
when: writing or changing tests, or adding behaviour that should have one
---

# Testing

## Watch it fail first

Write the test, run it, see it fail **for the reason you expect**. Only then make
it pass.

A test written after the code passes on its first run. You never see it fail, so
you never learn whether it *can* — and a test that cannot fail is a comment that
costs CI time.

When the failure is not the one you expected — an import error, a fixture problem,
a different assertion — fix that before writing any implementation. A test that
fails for the wrong reason will pass for the wrong reason too.

## Test through the front door

Call what a caller would call. A test reaching into a private helper is coupled to
today's implementation and will break on a refactor that changed no behaviour —
which trains people to delete tests during refactors.

## One reason to fail

If a test can fail three ways, its failure tells you almost nothing. Split it.

The name should say what broke: `test_upload_rejects_files_over_limit`, not
`test_upload_2`. In a year the ticket is gone and the name is the documentation.

## Assert on behaviour, not on shape

```python
# Brittle: fails when an unrelated field is added
assert response.json() == {"id": 1, "name": "x", "created": "..."}

# Durable: fails when the thing you care about breaks
assert response.json()["name"] == "x"
```

## Never make a test pass by weakening it

Widening an assertion, adding a skip, deleting a case — each converts a failing
test into a silent one. The bug is still there; only the signal is gone.

If an existing test fails after your change, that is information. Either the change
is wrong, or the test encoded the old behaviour deliberately. Work out which. If you
do change a test, say in the commit message that you did and why.

## What does not need a test

Config, generated code, thin delegation with no logic, and one-line pass-throughs.
Tests for these cost maintenance and catch nothing. Spend the effort on the branch
you are least sure about instead.
