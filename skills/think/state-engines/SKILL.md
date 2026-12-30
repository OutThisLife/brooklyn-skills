---
name: state-engines
description: >-
  Design or audit state engines, session/controller state structs, correlated
  flags, and boundary patterns across any language (Rust, Swift, TypeScript,
  Python). Use when adding fields with shorter lifespans than their owner,
  resetting fields by hand, modelling phases or async lifecycles, or choosing
  factories, adapters, decorators, proxies, composites, or singletons.
---

# State engines

Shape state so invalid combinations, stale timers, and forgotten resets cannot compile or silently leak across turns, requests, or gestures. Applies to any typed language (Rust, Swift, TypeScript, Python). For Rust-specific typestate, ownership, or event-loop borrowing details, also read `rust-state-machines` and `rust-event-loop-state`.

## 1. Scope data by lifespan

Every field belongs to the narrowest owner that shares its lifetime.

| Lifespan mismatch | Fix |
| --- | --- |
| Per-turn, per-request, or per-gesture fields sit flat on a session/controller struct and get cleared by hand | Group them into one product struct (`TurnState`, `DragSession`, `GoopVisualState`) replaced wholesale (`self.turn = TurnState::begin(...)`) |
| Mid-operation retries keep some fields while resetting others | Split attempt-scoped fields into a nested struct or one explicit `reset_attempt()` method so retry and fresh-start lifespans stay separate |
| Running tasks, timers, locks, or subscriptions (`AbortHandle`, `Task`, `Timer`, `NSEvent` monitors) live inside replaceable data | Keep side-effect handles in the imperative owner and tie cancellation to state exit (RAII `Drop`, `Effect.cancel(id:)`, or one `cancel_all()`) so transitioning away always tears them down |

When a reset block clears 4+ fields by hand, or appears in two entry points, replace it with one grouped value.

## 2. Make illegal states unrepresentable

Model exclusive phases as algebraic sum types (enums / discriminated unions with payloads) rather than parallel booleans or nullable fields:

- **Flat phase flags** (`busy` + `recovering` + `ending`, or `loading` + `error` + `data`): collapse into a tagged enum whose variants carry only the data valid in that phase.
- **Hierarchical substates** (Harel statecharts): nest leaf phases under a compound parent (`Active(Preparing | Streaming | Recovering)`) when multiple phases share a transition like `Cancel`, `Stop`, or `Disconnect`, so that transition is handled once.
- **State-scoped timers and entry/exit cleanup** (`gen_statem` `state_timeout` / TCA cancellable effects): bind timeouts and in-flight work to the phase that spawned them, and check generation or cancel on exit so late completions cannot corrupt a newer session.
- **Boolean blindness & stringly types**: replace multi-bool parameters with named enums or option structs, and parse raw strings/IDs into newtypes at the boundary ("parse, don't validate").
- **Independent observations**: keep flags that legitimately coexist as plain fields; do not invent a state machine around independent facts.

## 3. Pure core, explicit effects at the edges

- Mutate correlated state atomically behind one transition method or pure reducer (`(state, event) -> (next_state, effects)`), keeping I/O, process spawning, and timers in the outer shell.
- Consume the previous state value when a transition invalidates it so stale data cannot survive the move.
- Return named outcome enums for expected domain branches; reserve `Result` / exceptions for unrecoverable technical failures.

## 4. Structural patterns without OOP boilerplate

Use each pattern in its idiomatic typed form when concrete variation already exists (two or more real implementations or callers branching on kind):

| Pattern | When to use | Idiomatic shape |
| --- | --- | --- |
| **Factory / Abstract Factory** | Callers branch on provider, transport, or card kind to build a family of objects or run startup side effects | One factory function/type per family taking typed config/capabilities; keep setup side effects explicit at creation |
| **Polymorphism** | Multiple behaviors behind one contract | Closed set known at compile time: `enum` dispatch (exhaustive `match`). Open/heterogeneous seam: trait / protocol (`dyn Trait` / `any Protocol`) |
| **Decorator / Middleware** | Cross-cutting rule repeats around actions (idempotency, auth refresh, retries, redaction, telemetry) | Composable wrapper around the edge boundary instead of duplicating checks inside each handler |
| **Proxy** | Access control, short-TTL caching, or crossing an IPC/FFI boundary | Thin gatekeeper owning the cache, lock, or wire call |
| **Composite** | Recursive tree where leaves and groups share traversal, layout, or validation | Recursive ADT (`enum` / protocol tree) with uniform folds |
| **Singleton** | App-wide service coordinator or hardware/OS registry | Keep it a thin coordinator over cohesive state structs with single-owner transitions, never a mutable flat bag of loose vars |

When only one implementation exists today, keep a concrete type and extract the seam when the second one arrives.

## 5. Audit checklist

Before calling a state change done, verify:

1. Every new field sits in the struct matching its lifespan, not flat on a longer-lived owner.
2. Every exclusive phase is an enum variant carrying its own payload, with no `unreachable!()` branches.
3. Duplicate, cancel, retry, timeout, and shutdown transitions cancel every spawned handle and leave no stale UI or timer behind.
