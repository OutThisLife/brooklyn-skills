---
name: state-engines
description: >-
  Design or audit state engines, session/controller state structs, correlated
  flags, and boundary patterns across any language (Rust, Swift, TypeScript,
  Python). Use when adding fields with shorter lifespans than their owner,
  resetting fields by hand, modelling phases or async lifecycles, or choosing
  factories, adapters, or strategies.
---

# State engines

Shape state so invalid combinations and forgotten resets cannot compile or silently leak across turns, requests, or gestures. Applies to any typed language (Rust, Swift, TypeScript, Python). For Rust-specific typestate, ownership, or event-loop borrowing details, also read `rust-state-machines` and `rust-event-loop-state`.

## 1. Scope data by lifespan

Every field belongs to the narrowest owner that shares its lifetime.

| Lifespan mismatch | Fix |
| --- | --- |
| Per-turn, per-request, or per-gesture fields sit flat on a session/controller struct and get cleared by hand | Group them into one sub-struct (`TurnState`, `AttemptState`, `DragState`) replaced wholesale (`self.turn = TurnState::begin(...)`) |
| Mid-operation retries keep some fields while resetting others | Split attempt-scoped fields into a nested struct or one explicit `reset_attempt()` method so retry and fresh-start lifespans stay separate |
| Running tasks, timers, locks, or subscriptions (`AbortHandle`, `Task`, `Timer`) live inside replaceable data | Keep side-effect handles outside replaceable data structs so transitions cancel them explicitly instead of dropping them silently |

When a reset block clears 4+ fields by hand, or appears in two entry points, replace it with one grouped value.

## 2. Make illegal states unrepresentable

Audit structs for fields that must change together:

- **Parallel booleans or `Option`s encoding one exclusive phase** (`busy` + `recovering` + `ending`, or `loading` + `error` + `data`): collapse into a tagged enum / discriminated union whose variants carry only the data valid in that phase.
- **Boolean blindness** (functions taking two or more booleans): replace with named domain enums or an options struct.
- **Stringly typed closed sets or raw IDs**: parse into enums or newtypes at the boundary.
- **Independent observations**: keep flags that legitimately coexist as ordinary fields; do not wrap independent facts in a state machine.

## 3. Own transitions in one place

- Mutate correlated state atomically behind one transition method or pure reducer (`(state, event) -> (next_state, effects)`), leaving I/O and task spawning at the edge.
- Consume the previous state value when a transition invalidates it (typestate or enum replacement) so stale data cannot survive the move.
- Return named outcome enums for expected domain branches; reserve `Result` / exceptions for unrecoverable technical failures.

## 4. Boundary patterns without boilerplate

Reach for a classic pattern only when concrete variation already exists (two or more real implementations or callers branching on kind):

| Pressure | Pattern |
| --- | --- |
| Callers branch on provider/transport/format kind to construct or pick behavior | Factory + capability/adapter interface |
| Cross-cutting concern (logging, retries, idempotency, auth, rate limits) repeats around actions | Middleware / decorator wrapping the edge |
| One core rule serves multiple hosts or wire formats | Adapter at the boundary; keep core pure |
| Only one implementation exists today | Keep a concrete type; extract a seam when the second one arrives |

## 5. Audit checklist

Before calling a state change done, verify:

1. Every new field sits in the struct matching its lifespan (not flat on a longer-lived owner).
2. Every exclusive phase is an enum variant carrying its own payload, with no `unreachable!()` branches.
3. Duplicate, cancel, retry, timeout, and shutdown transitions all reset or cancel the exact right handles.
