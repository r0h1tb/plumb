---
title: TypeScript
when: editing TypeScript or JavaScript (*.ts, *.tsx, *.js, *.jsx)
---

# TypeScript

Only the things that are commonly got wrong. Everything else: follow the file you
are editing.

## `any` is a hole in the type system

Each one silently disables checking for everything downstream of it. When a type is
genuinely unknown, `unknown` is the honest word — it forces a narrowing at the
boundary, which is exactly where the check belongs.

`as` is the same problem with better manners. `value as User` asserts something the
compiler could not confirm; if you are wrong, the failure surfaces far away.

## Narrow at the edge

Data from the network, `localStorage`, `JSON.parse` or a query param is not the
shape its type annotation claims. Validate once, at the boundary, and let the
inside of the system trust its types.

## `strictNullChecks` is not optional

If it is off, the type system is describing a program that does not exist. Turning
it on is a one-time cost; leaving it off is a permanent one.

## Async

`await` inside a loop serialises. When the calls are independent, `Promise.all`.
When they are not, keep the loop and say why in a comment.

A floating promise is a silently-swallowed error. Either `await` it or attach a
`.catch`.

## React, where it bites

- Effects need the dependency array to be honest. A missing dep is a stale closure,
  which reads as "sometimes it shows the old value".
- Keys are identity, not position. `key={index}` on a reorderable list corrupts
  state.
- Derived state does not belong in `useState`. Compute it during render.

## Imports

Match the file: if the project uses path aliases, use them; if it uses relative
imports, do that. Mixing the two in one codebase makes moving files harder for
everyone.
