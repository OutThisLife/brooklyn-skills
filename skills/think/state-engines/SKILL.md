---
name: state-engines
description: >-
  Design or audit state engines, session/controller state structs, correlated
  flags, query/mutation effect pipelines, and boundary patterns across any
  language (TypeScript, Rust, Swift, Python). Use when adding fields with
  shorter lifespans than their owner, resetting fields by hand, modelling phases
  or async lifecycles, separating reactive reads from transitions, or choosing
  factories, adapters, decorators, proxies, composites, or singletons.
---

# State engines

Shape state so invalid combinations, stale timers, and forgotten resets cannot compile or silently leak across turns, requests, or gestures. Applies to any typed language (TypeScript, Rust, Swift, Python). For Rust-specific typestate, ownership, or event-loop borrowing details, also read `rust-state-machines` and `rust-event-loop-state`.

## 1. Scope data by lifespan

Every field belongs to the narrowest owner that shares its lifetime.

| Lifespan mismatch | Fix |
| --- | --- |
| Per-turn, per-request, or per-gesture fields sit flat on a session/controller object and get cleared by hand | Group them into one product value (`TurnState`, `RequestState`, `DragSession`) replaced wholesale (`session.turn = beginTurn(...)`) |
| Mid-operation retries keep some fields while resetting others | Split attempt-scoped fields into a nested object or one explicit `resetAttempt()` transition so retry and fresh-start lifespans stay separate |
| Running tasks, timers, locks, or subscriptions (`AbortController`, `CancellationToken`, `Task`, `Timer`, event listeners) live inside replaceable data | Keep handles in the imperative owner and tie cancellation to state exit (RAII `Drop`, `AbortController.abort()`, `Effect.cancel(id:)`, or one `CancelScope`) so transitioning away always tears them down |

When a reset block clears 4+ fields by hand, or appears in two entry points, replace it with one grouped value.

## 2. Make illegal states unrepresentable

Model exclusive phases as algebraic sum types (discriminated unions / tagged enums with payloads) rather than parallel booleans or nullable fields:

- **Flat phase flags** (`busy` + `recovering` + `ending`, or `loading` + `error` + `data`): collapse into a tagged union (`{ tag: "loading" } | { tag: "failed", reason }` / `enum Phase`) whose variants carry only the data valid in that phase.
- **Hierarchical substates** (Harel statecharts): nest leaf phases under a compound parent (`Active(Preparing | Streaming | Recovering)`) when multiple phases share a transition like `Cancel`, `Stop`, or `Disconnect`, so that transition is handled once.
- **State-scoped timers and entry/exit cleanup** (`gen_statem` `state_timeout` / XState invoked actors / TCA cancellable effects): bind timeouts and in-flight work to the phase that spawned them, and guard completions with a generation/run ID or cancel on exit so late callbacks cannot corrupt a newer run.
- **Boolean blindness & stringly types**: replace multi-bool parameters with named unions/enums or option objects, and parse raw strings/IDs into branded types or newtypes at the boundary ("parse, don't validate").
- **Independent observations**: keep flags that legitimately coexist as plain fields; reserve state machines for coupled lifecycles.

## 3. Pure core, explicit effects, reads vs. writes

- Mutate correlated state atomically behind one pure reducer (`(state, event) -> (nextState, effects)`), keeping I/O, network calls, process spawning, and timers in the outer shell.
- Separate **Queries** (pure reads: cacheable, in-flight deduped, safe to retry) from **Mutations** (side-effecting writes: idempotency-keyed, guarded by an outbox or idempotency proxy, never blindly retried).
- Model **optimistic updates** explicitly in the state type: reversible edits enter a `Pending { optimistic, rollback }` state so UI updates immediately, reconciles silently on ack, and rolls back in place with the reason on failure; irreversible mutations (payments, outbound sends, deliveries) stay visibly `InFlight` until confirmed.
- Split **writes/lifecycles** from **reads/UI**: top-down state engines own transitions, invariants, and cancellation; bottom-up reactive projections (TypeScript signals/atoms/TanStack Query/Jotai, Swift `@Observable`, Rust snapshot streams) drive derived views and caches. Keep independent reactive atoms read-only over engine snapshots rather than letting hooks mutate lifecycle flags directly.
- Consume or replace the previous state value on invalidating transitions so stale data cannot survive. Return named outcome unions for expected domain branches; reserve `Result` / exceptions for unrecoverable technical failures.

## 4. Structural patterns without OOP boilerplate

Use each pattern in its idiomatic typed form when concrete variation already exists (two or more real implementations or callers branching on kind):

| Pattern | When to use | Idiomatic shape |
| --- | --- | --- |
| **Factory / Abstract Factory** | Callers branch on environment, provider, or transport to build a coherent dependency bundle (`LiveEnv` vs `ReplayEnv`) or run startup side effects | One factory function/type per family taking typed config/capabilities; keep setup side effects explicit at creation |
| **Polymorphism** | Multiple behaviors behind one contract | Closed set known at compile time: tagged union / `enum` dispatch (exhaustive `switch` / `match`). Open/heterogeneous seam: interface / trait / protocol |
| **Decorator / Middleware** | Cross-cutting rule repeats around queries or mutations (in-flight dedupe, TTL cache, idempotency, auth refresh, retries, redaction, telemetry) | Composable wrapper around the edge boundary instead of duplicating checks inside each handler |
| **Proxy** | Access control, idempotency gating (`OutboxProxy`), lazy token refresh, short-TTL caching, or crossing an IPC/FFI boundary | Thin gatekeeper owning the cache, lock, or wire call without the reducer knowing it exists |
| **Composite** | Recursive tree where leaves and groups share execution, cancellation, or layout (`Effect.batch`, `CancelScope` trees) | Recursive ADT / union tree with uniform folds |
| **Singleton** | App-wide runtime coordinator or hardware/OS registry | Keep it a thin coordinator over cohesive state machines and `CancelScope` maps, never a mutable flat bag of loose vars |

When only one implementation exists today, keep a concrete type and extract the seam when the second one arrives.

## 5. Reuse and scale

Check maintained libraries before hand-rolling when they fit the repo's runtime boundary:

- **TypeScript:** XState (hierarchical statecharts + actors), Effect (typed effect algebra, dependency layers, structured concurrency), and TanStack Query / Jotai / signals for the reactive read/cache layer.
- **Rust:** `statig` (hierarchical state machines, `no_std`/wasm), `crux_core` (pure core + `Command` effects when the native UI shell runs async I/O across FFI).
- **Swift:** Composable Architecture / TCA (reducers, `@Dependency` abstract factory, cancellable effects, `TestStore`), `swiftui-atom-properties` or native `@Observable` for reactive read projections.

Once a codebase has 3+ stateful features and owns its own runtime boundary (for example, a shared core across multiple clients), centralize once on a small shared engine module with five primitives:

1. Pure `Machine` reducer (`(state, event) -> (state, Command<Effect>)`).
2. Composable `Command` algebra (`none`, `one`, `batch`, `cancel(scopeKey)`, `after(key, dur, event)`, `debounce(key, dur, fx)`).
3. One `Runtime` owning the mailbox, hierarchical `CancelScope` tree, and a ring buffer of recent `(event, oldPhase -> newPhase, effects)` transitions for bug reports and telemetry.
4. Shared `Env` middleware stack (clock, deduped/cached `QueryBus`, idempotency-guarded `MutationBus`).
5. One `TestHarness` that feeds event lists, steps a virtual clock, and asserts exact `(state, effects)` without mocks.

## 6. Audit checklist

Before calling a state change done, verify:

1. Every new field sits in the owner matching its lifespan, not flat on a longer-lived struct or class.
2. Every exclusive phase is a tagged variant carrying its own payload, with no `unreachable` / impossible branches.
3. Queries stay pure/cacheable, mutations carry idempotency keys through the edge guard, and reactive views read snapshots instead of mutating lifecycle flags.
4. Duplicate, cancel, retry, timeout, and shutdown transitions cancel every spawned handle and leave no stale UI or timer behind.
