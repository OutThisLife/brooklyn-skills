---
name: perf
description: >-
  The general profile-driven perf loop for any language or runtime: baseline,
  profile, fix the real hot path, re-measure. Use for /perf, "this is slow",
  or optimization work.
---

# Perf

The general performance loop. Profiling (CPU profile, flamegraph, memory
snapshot, trace) is the usual tool, but the loop is the same regardless of which
one fits.

## Loop

1. Reproduce the slow path and capture a baseline number — time, memory, FPS,
   request latency, whatever matters here.
2. Profile to find the real hot path: CPU profile / flamegraph / memory snapshot
   / trace as fits. Reuse the repo's existing profiler; don't build a parallel
   harness.
3. Read the profile, not your intuition — fix the actual hot path.
4. Re-measure. Record before/after in the PR title/description.
5. Ship in topical commits (`pr-update`), `clean`, keep CI green.

## Native macOS animation

- Start with the repo's own runner and its doc. Use raw Instruments only for what it doesn't capture.
- Measure the hitch time ratio (ms late per second) inside a marked window, not fps. Apple's bands: ≤10 good, ≤25 warning, >25 critical. Tag each hitch: app late (main thread, SwiftUI, CA commit) or render server/GPU late. Core Animation FPS isn't available on macOS.
- Mark the window with `OSSignposter(subsystem:, category: .pointsOfInterest)` `beginAnimationInterval`/`endInterval`.
- Record on a visible window, attached by pid (never to the user's installed app), with the Blank template and only the instruments you need: `xcrun xctrace record --template Blank --instrument Hitches --instrument 'Points of Interest' [--instrument SwiftUI|'Time Profiler'|Hangs] --attach <pid> --time-limit 4s --no-prompt --output <file>`. The stock Animation Hitches template can hang on stop under load.
- Export `--toc` first; table names change between Xcode versions. Then one table at a time: `xctrace export --input <trace> --xpath '/trace-toc/run[@number="1"]/data/table[@schema="hitches"]'`. Useful schemas: `hitches*`, `swiftui-updates`, `swiftui-causes`, `potential-hangs`.
- For cause, pair the SwiftUI instrument (long body updates, update counts) with Time Profiler. Processor Trace (M4+) catches per-frame costs sampling misses; Metal System Trace or `MTL_HUD_ENABLED=1` for Metal views only.
- Check the usual SwiftUI suspects first: a `TimelineView` per row, an FFI or model call per frame in `body`, fast-changing environment values, a SwiftUI fallback row mounted mid-animation where neighbours draw natively. A short UI flourish that must survive a busy main thread belongs in a Core Animation animation (sampled once from the source curve), not a per-frame callback.
- xctrace is slow and noisy under load (a 2 s capture can take minutes). Check `uptime` and label numbers taken under load as rough.

## Web

For big product grids, serverless caches, idle CPU and memory growth, read [references/web.md](references/web.md).

## Don't

- Optimize by guess before profiling.
- Fiddle with the measurement system instead of improving perf.
- Run a full suite or profile that overwhelms the machine — scope the run.
- Report gains you didn't measure.
