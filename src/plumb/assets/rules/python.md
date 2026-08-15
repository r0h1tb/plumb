---
title: Python
when: editing Python files (*.py)
---

# Python

Only the things that are commonly got wrong. Everything else: follow the file you
are editing.

## Match the file you are in

Before adding anything, look at how the surrounding module already does it — error
handling, typing depth, import style, docstring convention. A correct pattern that
contradicts its neighbours makes the file worse, not better.

## Exceptions

```python
except Exception:          # catches KeyboardInterrupt's siblings, hides real bugs
    pass
```

Catch the exception you can actually handle, and let the rest travel. When you must
catch broadly — a hook, a plugin boundary, a worker loop — say why in a comment,
because the next reader will otherwise assume it is a mistake.

Preserve the chain: `raise ProcessingError(...) from exc`. Dropping `from` throws
away the traceback that explains the failure.

## Mutable defaults

```python
def add(item, target=[]):     # the same list, forever, across every call
def add(item, target=None):   # then: target = [] if target is None else target
```

## Paths

`pathlib` over `os.path` in new code. `Path(a) / b`, not `os.path.join`, and never
f-string concatenation for paths.

## Type hints where they earn it

Public functions and anything crossing a module boundary. Not every local variable
— annotations that restate the obvious are noise, and `x: int = 0` helps nobody.

## Comprehensions

Fine one level deep. At two, write the loop — a nested comprehension is
write-only code.

## Don't reach for a dependency first

The standard library covers more than people expect: `dataclasses`, `functools`,
`itertools`, `pathlib`, `collections`, `contextlib`, `sqlite3`, `json`. Adding a
dependency is a permanent decision about someone else's supply chain.
