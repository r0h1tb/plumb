## Step 3 — RED

Write the failing test before the fix. Not after, not alongside.

### The test must

- **Go through a real entry point.** Call the function or endpoint a caller would
  call. A test that reaches into a private helper pins your implementation, not the
  behaviour, and will pass again the moment someone refactors.
- **Fail for the documented reason.** Run it. Read the failure. It must be *the
  symptom from step 1* — not an import error, not a fixture problem, not a
  different assertion. A test that fails for the wrong reason will pass for the
  wrong reason too.
- **Name the bug.** `test_upload_preserves_filename_for_large_files`, not
  `test_bug_1234`. In a year the ticket is gone and the name is all that is left.

### Why this order is not negotiable

A test written after a fix passes on the first run, and you learn nothing from it.
You never see it fail, so you never learn whether it *can* fail — and a test that
cannot fail is a comment with a runtime cost.

Watching it go red is the only moment you get evidence that the test is wired to
the bug.

### Record it

```
E2: pytest tests/test_upload.py::test_upload_preserves_filename → FAILED,
    AssertionError: '' != '12MB.pdf'   ← matches E1
```

The `← matches E1` is the point. Your test now reproduces the reported symptom, in
CI, forever.
