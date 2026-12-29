---
name: perf
description: >-
  The profile-driven perf loop for any language or runtime: baseline, profile,
  fix the real hot path, re-measure. Use for /perf, "this is slow", stutter,
  memory growth, slow launch, an app that's hot when idle, slow builds, or
  optimization work in Rust, Swift, web, GPU or shader code.
---

# Perf

The general performance loop. Profiling (CPU profile, flamegraph, memory
snapshot, trace) is the usual tool, but the loop is the same regardless of which
one fits. Run the loop, pick the tool from the table, then read only the
sections for your symptom and stack. Noise and Reporting apply every time.

## Loop

1. Reproduce the slow path and capture a baseline number — time, memory, FPS,
   request latency, whatever matters here. Done when the same steps give the
   same number twice, within a spread you've written down.
2. Profile to find the real hot path: CPU profile / flamegraph / memory snapshot
   / trace as fits. Reuse the repo's existing profiler; don't build a parallel
   harness. Done when you can name a function, pass, query or resource and its
   share of the total.
3. Read the profile, not your intuition — fix the actual hot path. One change
   per measurement, in this order: stop doing the work, do it once, do it later
   or off the critical path, do it in a batch, then make it faster.
4. Re-measure. Record before/after in the PR title/description.
5. Ship in topical commits (`pr-update`), `clean`, keep CI green.

A function that is 5% of the time can give you at most 5%. Work that out before
writing the fix.

## Pick the tool

First split **busy** from **waiting**. Wall time well above CPU time means the
thread is blocked on I/O, a lock, IPC, the network or the GPU. A CPU profile
only shows running threads, so it will point at the wrong thing.

| Symptom | First tool | Section |
| --- | --- | --- |
| Slow once, then fine | Cold vs warm runs, File Activity, a network waterfall. Suspect caches, lazy init, shader compiles | Noise, then your stack |
| Slow every time, CPU busy | Time Profiler, `samply`, DevTools Performance | Rust, Swift, Web |
| Slow every time, CPU idle | System Trace, request timings, query plans | Swift: hangs, Rust: async and locks |
| Stutter or dropped frames | Hitches, plus the CPU/GPU split | Native macOS animation, GPU |
| UI freezes, then catches up | Hangs + Time Profiler | Swift: hangs |
| Memory keeps growing | `footprint`, then `leaks` and `heap` diffs, heap snapshots | Swift: memory, Rust: allocations, Web: idle |
| Slow launch | App Launch template, `dyld Activity` | Swift: launch |
| Hot or busy when idle | `top` idle wakeups, `sample`, Power Profiler | Swift: idle, Web: idle |
| Frame time follows window size | GPU timing, then a resolution test | GPU |
| Slow build | `cargo build --timings`, `-showBuildTimingSummary` | Slow builds |

## Noise

- Measure the build that ships. Debug builds move the hot spot, they don't just scale it.
- Do at least 5 runs after one throwaway. Report the median and the min–max, never the best run. For latency, also report p95; an average hides the stalls people complain about.
- Interleave the versions (A B A B), not all of A then all of B. Thermals and background load drift, and drift looks exactly like a win.
- Same machine, power source, display, window size, data and build flags on both sides. Before each batch check `uptime` (load), `pmset -g therm` (throttling) and `pmset -g | grep lowpowermode`.
- Keep cold and warm apart, and say which you measured. Cold means a new process with empty caches; `sudo purge` drops the disk cache on macOS. A warm rerun says nothing about cold.
- If a build queue or lock wraps the tool, wall time includes the wait. Use the tool's own reported duration.
- Profiling isn't measuring. Instruments adds overhead, so find the work with it, then time the fix without it.
- **A real win**: the new median falls outside the old min–max, or the benchmark's change interval doesn't cross zero, and it repeats in a second batch. Anything smaller is "no measured change". Say that and drop the patch unless it's also simpler.
- When comparing two traces, compare total samples first. A function's *share* can fall while its absolute time rises, because everything else got slower too.
- **Stop** when the target is met, when the next fix is worth less than the spread, or when the profile is flat. A flat profile means the next win is a different algorithm or doing less, not more tuning.

## Native macOS animation

- Start with the repo's own runner and its doc. Use raw Instruments only for what it doesn't capture.
- Measure the hitch time ratio (ms late per second) inside a marked window, not fps. Apple's bands: ≤10 good, ≤25 warning, >25 critical. Tag each hitch: app late (main thread, SwiftUI, CA commit) or render server/GPU late. Core Animation FPS isn't available on macOS.
- Mark the window with `OSSignposter(subsystem:, category: .pointsOfInterest)` `beginAnimationInterval`/`endInterval`.
- Record on a visible window, attached by pid (never to the user's installed app), with the Blank template and only the instruments you need: `xcrun xctrace record --template Blank --instrument Hitches --instrument 'Points of Interest' [--instrument SwiftUI|'Time Profiler'|Hangs] --attach <pid> --time-limit 4s --no-prompt --output <file>`. The stock Animation Hitches template can hang on stop under load.
- Export `--toc` first; table names change between Xcode versions. Then one table at a time: `xctrace export --input <trace> --xpath '/trace-toc/run[@number="1"]/data/table[@schema="hitches"]'`. Useful schemas: `hitches*`, `swiftui-updates`, `swiftui-causes`, `potential-hangs`.
- For cause, pair the SwiftUI instrument (long body updates, update counts) with Time Profiler. Processor Trace (M4+) catches per-frame costs sampling misses; Metal System Trace or `MTL_HUD_ENABLED=1` for Metal views only.
- Check the usual SwiftUI suspects first: a `TimelineView` per row, an FFI or model call per frame in `body`, fast-changing environment values, a SwiftUI fallback row mounted mid-animation where neighbours draw natively. A short UI flourish that must survive a busy main thread belongs in a Core Animation animation (sampled once from the source curve), not a per-frame callback.
- xctrace is slow and noisy under load (a 2 s capture can take minutes). Check `uptime` and label numbers taken under load as rough.

## Swift and Mac apps

Profile an optimized build with its dSYM. For exact tables, export and parse as
above. Two things about the export:

- Allocations and Leaks data can't be exported. Use `leaks`, `heap` and `footprint` below, or open the trace in Instruments.
- The XML stores each repeated value once with an `id`, then points to it with `ref`, so `grep | sort | uniq -c` miscounts. Resolve the refs. This prints self time per function from a `time-profile` export (the leaf can be an inlined frame):

```python
import sys, collections, xml.etree.ElementTree as ET
ids, own = {}, collections.Counter()
for _, e in ET.iterparse(sys.argv[1]):
    if e.get("id"): ids[e.get("id")] = e
    if e.tag != "row": continue
    get = lambda x: ids[x.get("ref")] if x.get("ref") else x
    w, bt = e.find("weight"), e.find("tagged-backtrace")
    if w is None or bt is None: continue
    leaf = next(iter(get(bt)), None)
    if leaf is not None: own[get(leaf).get("name")] += int(get(w).text)
total = sum(own.values())
for name, ns in own.most_common(25): print(f"{ns/1e6:9.1f} ms {100*ns/total:5.1f}%  {name}")
```

Xcode 27.3 and later can skip the XML: `xcrun xctrace show` prints call trees, summaries and lists, and `xcrun xctrace triage` summarizes the hangs. Older versions don't have either.

Time Profiler samples on a timer; CPU Profiler samples on cycles, so it doesn't undercount fast cores or line up with periodic work. Prefer CPU Profiler for pure CPU tuning. If you can't record a trace, `sample <pid> 5 -file out.txt` gives a readable call tree of what every thread is doing, waiting included.

### Launch

- Record: `xcrun xctrace record --template 'App Launch' --no-prompt --output launch.trace --launch -- <App>.app/Contents/MacOS/<App>`. Before Xcode 27.3, `--launch` can leave a second, suspended copy running. Quit it before the next run.
- Compare warm launches (quit, wait a few seconds, relaunch), since they're steadier. Measure cold ones separately, after a reboot. For the number itself use `XCTApplicationLaunchMetric`, not the trace.
- Find the slow phase first:
  - **Before `main`**: embedded third-party frameworks, C++ static constructors, ObjC `+load`, `__attribute__((constructor))`. Measure with the `dyld Activity` instrument; `DYLD_PRINT_STATISTICS` no longer prints anything. Fix by linking statically, using mergeable libraries (`MERGED_BINARY_TYPE = automatic`), or moving initializers behind first use. Swift globals are already lazy and rarely the cause.
  - **`main` to first frame**: work in `App.init`, the app delegate or the root view. In order: opening or migrating a database, reading and decoding files, SDK setup, loading the whole library when the first screen needs 20 rows, building hidden windows and tabs. Load what the first frame shows and defer the rest.
  - **First frame to usable**: no system metric covers this. Mark it yourself with an `OSSignposter` interval that ends when the real content is on screen.

### Hangs and main-thread work

- Budget: a click should cost the main thread well under 100 ms, and anything continuous (scroll, drag, resize) about 5 ms a frame. Apple's tools report a hang from 250 ms, so a clean Hangs track doesn't mean it feels fast.
- Record `--template 'Time Profiler'` (it includes hang data) and look only at the main thread inside the hang.
  - **Main thread busy**: fix the hottest function of yours in that window.
  - **Main thread blocked**: switch to `--template 'System Trace'` and find what it waited on and which thread released it.
- Usual causes, in order: synchronous file or database reads; decoding images or JSON; `DispatchQueue.sync`, a semaphore or a lock held by a background thread; synchronous XPC or system calls; layout or sorting over the whole list; formatters built per row.
- `Task { }` inside main-actor code stays on the main actor, so wrapping slow synchronous work in it only delays the freeze. Move the work to a `@concurrent` function (Swift 6.2+) or an actor and await it. With "nonisolated runs on the caller's actor" turned on, plain `nonisolated async` doesn't leave the main thread either. Check the thread in the trace.
- Don't send thousands of small updates to the main actor. Collect them and apply one batch per frame.
- In SwiftUI, count updates before timing them. A cheap `body` that runs 10,000 times is an invalidation bug: narrow what each view reads, give rows stable identity, and pass values instead of the whole model. Treat a single body over about 0.5 ms as long.

### ARC, allocations and generics

- `swift_retain`, `swift_release`, `swift_allocObject` and `malloc` near the top of the profile mean object churn. Look one frame up for the caller.
- Usual causes, in order: arrays, strings and closures built inside a loop; copy-on-write copies because a second reference is alive during mutation; `any Protocol` in the hot loop; generic code that wasn't specialized across a module; class instances where a struct would do; Swift/ObjC string and array bridging.
- Try first: reserve capacity, mutate in place, hoist the closure or formatter, use a concrete type or `some`, mark classes `final`. For tight loops over contiguous data use `Span` (Swift 6.2+), which skips the retain traffic safely. `@inlinable` fixes cross-module specialization but becomes part of the API.
- `autoreleasepool { }` around each iteration of a batch job that touches ObjC APIs flattens the memory spike.

### Leaks and memory growth

1. Watch the right number. `footprint -p <pid>` is what the system charges you for; RSS isn't. `footprint -p <pid> --sample 2` follows it over time.
2. Repeat one action (open and close a window, switch documents) and wait for it to settle. One rise and then flat is a cache. A rise every time is growth.
3. Snapshot and diff: `leaks <pid> --outputGraph=a.memgraph`, do the action 10 times, save `b.memgraph`, then `heap --diffFrom=a.memgraph b.memgraph`. The class whose count rose by a multiple of 10 is your suspect.
4. Find who holds it: `leaks --traceTree=<address> b.memgraph` (get addresses with `heap --addresses=<Class> b.memgraph`). Launch with `MallocStackLogging=lite` to see where it was allocated.
5. If `heap` is flat but the footprint grows, it isn't objects. `vmmap -summary <pid>` shows the region: IOSurface and IOAccelerator are layers and GPU memory, CG image and ImageIO regions are decoded images.

- These tools can only inspect a process that allows debugging. A notarized release build usually refuses, so use a local optimized build.
- `leaks` finds unreachable memory only. "0 leaks" doesn't clear a cache, observer list or task that still holds everything.
- Usual causes, in order: a cache with no limit; full-size images decoded for thumbnails (cost is width × height × 4 bytes, not file size); closures, timers, display links and observers capturing `self`; long-lived `Task`s looping over an async sequence; closed windows still referenced; undo history.

### Idle CPU and energy

- An idle app should be near 0% CPU with few wakeups. Check it visible, hidden, covered by another window, and with the display asleep: `top -pid <pid> -stats pid,cpu,idlew,power -l 5 -s 2` and ignore the first sample. `idlew` is idle wakeups.
- `sample <pid> 5 -file idle.txt` names what is waking up. For watts and GPU time: `sudo powermetrics --samplers tasks,gpu_power --show-process-energy --show-process-gpu -n 5 -i 2000` (needs root).
- Usual causes, in order: an animation, `TimelineView` or display link running while nothing visible changes; polling timers; a blur or shader redrawing over static content; file watchers on a noisy folder; retry loops with no backoff.
- Fix: drive redraws from changes, stop when `NSWindow.occlusionState` loses `.visible`, give timers a tolerance of at least 10%, replace polling with notifications, and use `NSBackgroundActivityScheduler` for upkeep. `pmset -g assertions` shows whether you're keeping the Mac awake.

## Rust

### Build something you can profile

Profiles only work in the workspace root `Cargo.toml`; member crates' tables are ignored.

```toml
[profile.profiling]
inherits = "release"
debug = "line-tables-only"   # true if you need variables
strip = "none"               # release may strip, and this inherits it
```

`cargo build --profile profiling` writes `target/profiling/<name>`. Raw addresses instead of names mean the symbols are missing: on macOS add `split-debuginfo = "packed"` to get a `.dSYM`. Raw `_R…` names mean an old tool that can't read the current symbol format; update it or pipe through `rustfilt`.

### CPU

- macOS: `xcrun xctrace record --template 'Time Profiler' --time-limit 10s --no-prompt --output cpu.trace --launch -- target/profiling/<name> <args>`, or `--attach <pid>`. Export the `time-profile` table and use the script above.
- With `samply` installed: `samply record target/profiling/<name> <args>` opens a flamegraph with source in the browser. Good on macOS and Linux. Attaching to a running process on macOS needs `samply setup` once.
- Reading it: width is time, left to right is *not* order. A wide top frame is the hot code. A wide middle with many thin towers is dispatch or many small calls. If `malloc`, `free`, `memmove`, hashing or `drop` lead, look at the caller.

| Hot in the profile | Usual cause | Try first |
| --- | --- | --- |
| `malloc`, `free`, `drop` | `clone`, `format!`, `collect` or a new `Vec` per item | Reuse a buffer, `with_capacity`, borrow |
| `memcpy`, `memmove` | Types over 128 bytes, `Vec::remove(0)` | Box the big variant, `VecDeque`, `swap_remove` |
| SipHash | Default hasher on small internal keys | A faster hasher, only for keys an attacker can't choose |
| `read`, `write` syscalls | Unbuffered I/O, `println!` in a loop | `BufReader`, `BufWriter`, lock stdout once |
| `panic_bounds_check` | Indexing in the hot loop | Iterators, or slice to the known length first |
| `fmt`, `to_string` | Logging or keys built from strings | Check the log level first, use typed keys |
| Nothing stands out | The algorithm | Do less work |

When the profile names the spot, use the `rust-hot-path` skill for the code change if it's installed.

### Allocations and memory

- Counting: the `dhat` crate works everywhere. Put its global allocator and `let _profiler = dhat::Profiler::new_heap();` behind a feature, as the first line of `main`. `let _ =` drops it immediately and records nothing. Read total blocks for churn and "at t-gmax" for the peak.
- In a Mac process, Rust allocations show up in `heap`, `leaks` and Allocations as untyped `malloc[size]` blocks, so turn on `MallocStackLogging=lite` to get the call site.
- Growth without a leak is usually a `Vec` or `HashMap` that kept its largest capacity, an unbounded channel, an `Arc` cycle, or a cache with no limit.
- Pin the win: a `dhat` assertion on allocation count, or a `const` assert on `size_of`, stops the next refactor undoing it.

### Benchmarks

- Criterion is the default, Divan is lighter and has an allocation profiler. Both need `harness = false` on the `[[bench]]`. Use `hyperfine` for whole commands.
- Criterion before and after: `cargo bench --bench <name> -- --save-baseline before`, change, then `-- --baseline before`. Name the bench, or the flag also goes to the default test harness, which rejects it. Read the change *interval*, not the middle number.
- Prove it measured something: run two input sizes 10x apart. If the time barely moves, the compiler removed the work. Pass inputs through `std::hint::black_box` and return the result.
- Criterion exits 0 on a regression, so it can't gate CI. Shared runners are too noisy for time anyway; gate on instruction counts with Gungraun (Linux only).
- Use real data. Uniform random input flatters branch prediction and hides the long tail.

### Async and locks

- A stalled runtime looks like low CPU and high latency. The usual cause is blocking inside `async`: file I/O, a big parse, `std::thread::sleep`, a sync database call. As a rule of thumb, don't go more than 10–100 µs between `.await`s.
- Short blocking calls go in `spawn_blocking`. CPU work goes to a bounded pool such as `rayon`, because the blocking pool grows very large and will oversubscribe the cores. A long-lived loop gets its own thread.
- `tokio-console` shows long polls and tasks that never wake. It needs `console-subscriber`, tokio's `tracing` feature and `RUSTFLAGS="--cfg tokio_unstable"`, so keep it out of shipped builds.
- Lock contention: System Trace, or a `sample` full of `__psynch_mutexwait` or `__ulock_wait`. Fix in this order: do less while holding it, never hold it across `.await` or a callback, split it by key, swap an `Arc` snapshot for readers. `RwLock` is often slower than `Mutex` for short reads.
- More threads made it slower? Look for false sharing, a shared atomic counter, memory bandwidth, or work landing on efficiency cores.

### FFI

- Measure the crossing itself: time a no-op exported function, then one with the real payload. If the payload dominates, the problem is conversion, not the call.
- Generated bindings such as UniFFI copy strings and serialize records, options and lists each way. Objects cross as handles. So: one call that returns a batch, not one call per row; keep big state in Rust behind an object; send visible ranges or diffs; pass bulk bytes in one buffer.
- No FFI call per frame or per cell in a render path. Copy a snapshot over when the data changes.
- Put a signpost on the Swift side of each call so Rust time shows up as a named interval in Instruments.

### Compiler settings

Change these after the code, one at a time, and measure each. Check they arrived with `cargo build --release -v`.

- `codegen-units = 1`: slower build, usually somewhat faster code. Try first.
- `lto = "thin"`: most of the gain. `"fat"` is slower to link and sometimes better. `lto = false` still does LTO inside each crate; `"off"` is the real baseline.
- `panic = "abort"`: smaller, slightly faster, and it disables `catch_unwind`. Keep `"unwind"` if an FFI layer turns panics into errors, or one bad input will kill the whole app.
- `opt-level = "s"` and `"z"` save size but can turn off loop vectorization. Set a hot crate back to 3 with `[profile.release.package.<name>]`.
- Never ship `-C target-cpu=native`: it assumes your CPU and crashes with an illegal instruction on older ones. Name a baseline, or detect features at runtime. It's fine for a tool that only runs on the machine that built it.
- `RUSTFLAGS` in the environment replaces the flags in `.cargo/config.toml`, it doesn't add to them. That's how a setting silently disappears.
- A different allocator and PGO come last. Both can be real wins, and both need the same before/after as any other change.

## GPU

### CPU or GPU?

Decide this before touching a shader.

1. Shrink the render target to a quarter of the pixels (or the canvas to 1×1). Much faster means **GPU-bound on pixels**. No change means CPU, vertex work or a stall.
2. Compare CPU time per frame with GPU time per frame. Whichever fills the frame is the limit. If neither does but frames are still late, the two are waiting on each other: readback, too few frames in flight, or a late start.
3. FPS is capped by the display, so 60 can hide anything from 1 ms to 16 ms of work. Track milliseconds.
4. GPU clocks scale with load. A light scene can report *longer* passes because the GPU slowed down to save power. Compare under the same load, or hold the performance state in Instruments or the Metal debugger.

### Metal

- **HUD, first look.** Launch with `MTL_HUD_ENABLED=1`. Add `MTL_HUD_ENCODER_TIMING_ENABLED=1` for time per encoder type, `MTL_HUD_SHOW_VALUE_RANGE=1` for min and max, `MTL_HUD_LOG_ENABLED=1` for a log line each second (frame intervals and GPU times), and `MTL_HUD_LOG_SHADER_ENABLED=1` for shader compiles. Plain GPU time covers whole command buffers, gaps included, so trust encoder time more.
- **Metal System Trace, when frames are late.** `xcrun xctrace record --template 'Metal System Trace' --attach <pid> --time-limit 5s --no-prompt --output gpu.trace`. Look for gaps between vertex, fragment and compute work (a false dependency or a CPU wait), drawables held too long, and compiles mid-frame. Performance counters are off by default: choose the Performance Limiters set in Recording Options, or save `--show-recording-options` JSON, edit it and pass `--recording-options <file>`.
- **Frame capture, when one pass is slow.** Capture in Xcode, or launch with `MTL_CAPTURE_ENABLED=1` and write a `.gputrace` with `MTLCaptureManager`. Profile it, sort passes by time, then sort pipelines by shader cost and read the per-line numbers. The default Concurrent mode matches real life; Serial isolates each pass but its total isn't your frame time. Cost graphs and heat maps need M3 or later. Label every encoder and resource first.
- **Limiters.** The highest one names the bottleneck: ALU means math, texture sample means reads and filtering, buffer or memory means bandwidth. Low occupancy *with* low limiters means the GPU is starved, so go back to the CPU side.

### WebGPU and TypeGPU

- Request `timestamp-query` only if `adapter.features.has('timestamp-query')`, and time without it when it's missing. Put `timestampWrites` on each pass, resolve into a buffer, copy that to a mappable buffer. Values are nanoseconds in `BigUint64Array`: subtract as bigint first, then convert, and throw away negative results.
- **Browsers round the values.** Chrome documents 100 µs by default. WebKit merged 1 ms rounding with a random offset in December 2026, so a Safari that includes it can't see small passes at all. Check the browser you're in rather than assuming. To time a small pass, run it 50 times in a loop, or for local testing only turn on `chrome://flags/#enable-webgpu-developer-features`, which also removes privacy protections.
- Passes overlap, so per-pass times add up to more than the frame. Real GPU time is the latest end minus the earliest start. Use pass times to rank, and settle A/B questions by raising the load until the frame rate drops.
- TypeGPU: `.withPerformanceCallback((start, end) => …)` for one pipeline, quickly. It allocates a query set per pipeline and doesn't work in a shared pass. For several passes make one `root.createQuerySet('timestamp', 2 * passes)`, use `withTimestampWrites`, check `querySet.available` before `resolve()` and `read()`, and read a few times a second, not every frame.
- Limits: ask only for what you need from `adapter.limits` and keep a fallback. Asking for more can cost speed and fails outright on smaller devices.
- CPU side, in order: create pipelines and bind groups once; one `writeBuffer` into a big uniform buffer with dynamic offsets instead of one per object; instancing; render bundles for static draws (they save CPU only, and only when reused). In TypeGPU, each `with*` call makes a new wrapper, so don't chain them inside the frame loop.

### Shaders

Try these in order. The first two find most problems.

1. **Fewer pixels.** Render at 0.5–0.75 scale and upscale; blurs, glows, fog and noise can go to quarter size. Cap device pixel ratio: 3 costs 2.25 times as much as 2. Use a scissor or tighter geometry so empty areas cost nothing.
2. **Less overdraw.** Tint each layer at low opacity with additive blending to see it. Draw opaque things first, then alpha-tested, then transparent. `discard` and writing depth in the shader defeat early rejection. On Apple GPUs hidden opaque pixels are already free, so a depth pre-pass there is wasted work.
3. **Fewer texture reads.** Separate a blur into two passes, or downsample first. Use mipmaps, since reading a big texture small misses the cache. Prefer smaller formats and compressed textures, and pack channels that are read together. Bake static noise into a texture, but compare: cheap math can beat a read.
4. **Lower precision.** `half` in Metal, `f16` in WGSL (needs `shader-f16` and `enable f16;`, with an `f32` fallback). It frees registers and runs more threads at once. Write `0.5h`, because a bare `0.5` promotes the math back to `float`. Keep positions, depth, time and large UVs at 32 bits.
5. **Loops and branches.** Ray-march and noise-octave loops are the usual hot line: lower the step count, stop early, and scale steps with distance. Branching on a uniform is cheap. Branching per pixel can cost both sides, and texture reads inside it are the worst case. Move values that are constant per draw to the CPU, and per-vertex ones to the vertex stage.
6. **Registers.** Big local arrays with dynamic indexes and many live variables spill to memory and drop occupancy. Shrink or split the shader.

**Apple GPUs are tile-based**, so bandwidth is usually the limit and pass structure matters more than draw count.

- Every `load` and `store` moves the whole attachment between tile and main memory. Use `clear` or `dontCare` for load (`clear` in WebGPU), and `dontCare` / `discard` for store on anything nobody reads later, depth especially.
- Merge passes that draw to the same target. Each extra full-screen pass is a full write and a full read.
- In Metal, make depth, MSAA and intermediate targets `.memoryless` when they live inside one pass, and resolve MSAA in the pass that made it.
- Fragment-stage barriers are very expensive because they flush the tile.
- A 32-bit HDR format such as `rg11b10` has half the traffic of `rgba16float` when you don't need alpha.

**Compile stalls** look like a hitch the first time an effect appears and never again.

- Build pipelines before they're needed: `createRenderPipelineAsync` or `createComputePipelineAsync`, TypeGPU `initAsync()`, Metal's completion-handler variants, or an `MTLBinaryArchive` shipped with the app.
- Never compile Metal from source at runtime in a shipped app. Use function constants instead of generating source variants, and count your variants.
- Test with a cold shader cache. Your machine has had it warm for weeks.

**Readback stalls** show up as CPU time in a wait.

- Never block on `waitUntilCompleted` or await a `mapAsync` inside the frame. Read the result from two or three frames ago through a small ring of buffers.
- Better, keep it on the GPU: indirect draws let a compute pass decide counts and culling with no round trip.
- Don't write a buffer the GPU is still reading. Rotate three.

## Web

Start in DevTools Performance with CPU throttling, on a production build. Good at p75 is INP ≤ 200 ms, LCP ≤ 2.5 s and CLS ≤ 0.1. For a slow interaction, split it into input delay, processing and presentation, then fix the biggest. `long-animation-frame` entries name the script responsible in Chromium.

### Product grids

- Count requested and mounted images after a fixed scroll journey, not just visible cards. Native lazy loading still fetches hidden carousel slides. Keep the slide geometry and original carousel mechanics, mount covers first, and warm adjacent photos on pointer, touch, focus and selection.
- When each request has a big startup cost, separate network batches from rendered increments: fetch several screens at once, reveal the same small card count per intersection, and prefetch one batch ahead. Never mount the whole buffer or crawl the whole feed.
- Put the batch size in the query key, so an old short cached page can't look like the end of the list. Test rapid reveals, crossing a batch boundary without duplicate requests, the real end of the list, and reset across sort, search and filter keys.
- If you persist only the first page of an infinite query, keep that page's own fetch time. Later pages advance the query's timestamp, but mustn't extend stale prices or stock. Bound the storage, keep background revalidation, and test a fresh reload with delayed real responses plus rejection of an expired snapshot.
- A ready grid that stalls at the sentinel: read every entry in the IntersectionObserver delivery. Fast scrolling merges a leave and a re-entry for one target, so use its latest entry, not `entries[0]`. Log native batches and query readiness before blaming React closures or the network, then stress rapid reveals across batch boundaries.
- Report cold catalog loads apart from warm server and restored browser caches. Compare the same revision, viewport, device scale, product count and scroll steps, and save raw timings and profiles.

### Serverless caches

- Check caching after a process restart and again on the deployed platform. A warm local `Map` hides a multi-second catalog walk on every new instance. Compare exact product IDs, order and prices across the change, not just timing.
- In Next, a Pages API handler that needs persistent Data Cache SWR and `after()` has to become a real App Route. Wrap overloaded Apollo integrations in a request-only adapter for Route Handler types, and externalize `graphql` with `@apollo/server` so schema class identities stay shared.
- Measure upstream page sizes before caching. Large Shopify pages can pass the Data Cache's 2 MB entry limit: cache compressed, validated pages and decompress losslessly instead of dropping fields or storing one giant entry.
- If you also keep decoded catalogs in memory, bound the count and carry the oldest upstream page's original fetch time through storage. A cache read must not restart that TTL.
- Throttling, invalid payloads and failed required pages are errors, never the end of the catalog. Consume concurrent speculative pages in order, stop only at a successful short page, and settle the rest within the response lifetime. A failed refresh must not replace valid stale data with an empty array.
- Still slow once data is cached? Time a trivial empty query, since function startup alone may dominate. For public read-only GraphQL, use GET with a bounded URL, a POST fallback and Apollo's preflight header. Let the CDN cache only successful, unauthenticated JSON, briefly.
- Verify a real `x-vercel-cache: HIT` and report hits and misses separately. Update test request parsing and route interception for query-string GETs.

### Idle and retention

- Assert the browser's actual `innerWidth`, `innerHeight`, DPR and theme for every case; launch options aren't proof. Put units in helper names and reject ms/s mix-ups. Leave failed or misconfigured runs out of the totals.
- Keep idle counters, frame cadence, CPU/paint traces and heap snapshots separate. rAF cadence doesn't prove frames were presented, and CDP's GPU-process CPU time isn't GPU utilization.
- Check scroll *trajectory* too. Replay wheel input across nested scroll regions in both directions and record per-frame `scrollY`, wrong-direction deltas and total travel against what was requested. A page can report 60 FPS while native scrolling fights an in-flight Lenis animation. Use axis-specific prevention for horizontal carousels in vertical pages, keep truly independent vertical regions native, and test horizontal wheel, drag and keyboard separately.
- Compare memory after GC, with code and data caches warm, equal mounted content and real same-document route cycles. Inspect retaining paths when detached nodes stay. Heap snapshots and DevTools response buffers inflate native RSS, so separate tool overhead and bounded caches from real growth.
- Pause autoplay media off-screen, while hidden and under reduced motion. React to preference changes live, use the latest entry in merged visibility batches, and disconnect on unmount. If a headless tab never becomes hidden, report background behavior as unverified; switching tabs isn't proof.
- Test demand-driven animation on the real engine, not only a mocked scheduler: wheel, anchors, programmatic and native scroll, locks, time continuity across hide and resume, settle, and teardown. An idle decorative animation should freeze on its last pose and resume its active-time clock. Compare idle screenshots as well as draw counts, so a blank canvas can't pass as an optimization.

## Slow builds

Measure three builds separately, because they have different fixes: **clean**, **no change** (should be seconds), and **one-line edit** in a file you really edit. The last is the one people feel.

### Cargo

- `cargo build --timings` writes `target/cargo-timings/cargo-timing.html`. Look for one long bar everything waits on, a crate that blocks a staircase, slow build scripts, and a long final link or codegen tail.
- Rebuilding when nothing changed? `CARGO_LOG=cargo::core::compiler::fingerprint=info cargo build` says why. Usual causes: the editor and terminal using different flags or features on the same target folder, a changing `RUSTFLAGS`, or a build script with no `rerun-if-changed`.
- Try first: `cargo check` for the edit loop; `debug = "line-tables-only"` in `[profile.dev]`; drop unused features and duplicate versions (`cargo tree -d`); cut heavy proc macros; split the crate that blocks the staircase.
- Generic bloat: `cargo llvm-lines`, if installed. Many copies means keep a thin generic wrapper around one concrete inner function, and take `&mut impl Trait` rather than `impl Trait` by value in recursive code.
- `sccache` (`RUSTC_WRAPPER=sccache`, check `sccache --show-stats`) helps clean builds and CI. It can't cache incremental crates or anything that links (binaries, `cdylib`, proc macros), so it does little for the edit loop. Set `CARGO_INCREMENTAL=0` where you want hits.
- Put full LTO and `codegen-units = 1` in the shipping profile only.

### Xcode

- `xcodebuild -scheme <S> -derivedDataPath <tmp> build -showBuildTimingSummary`. The totals add up parallel tasks, so a category can be longer than the build. Use the Build Timeline in Xcode to see what's on the critical path before fixing the biggest number.
- Slow no-change build: usually a script phase with no declared inputs and outputs, which runs every time. Declare them, and skip upload scripts in Debug.
- Slow type checking: add `OTHER_SWIFT_FLAGS='$(inherited) -Xfrontend -warn-long-function-bodies=200 -Xfrontend -warn-long-expression-type-checking=200'` to one build. Then annotate types, break up long chained expressions, and split big view bodies.
- Debug settings: incremental compilation, `DEBUG_INFORMATION_FORMAT = dwarf`, active architecture only. `COMPILATION_CACHE_ENABLE_CACHING = YES` helps branch switches and clean builds. `xcodebuild clean` keeps that cache, so use a new derived data path for a truly cold number.
- A Rust library inside the app: make sure the script phase isn't building every architecture, or release mode, for a Debug run.

## Reporting

Put this in the PR and in your reply:

- **Before → after**, median and range, with units, like "open library 840 ms (810–905) → 310 ms (300–335), 7 runs each".
- **How**: machine, OS, build profile, data size, cold or warm, the exact command. Enough for someone else to repeat it.
- **Why it's faster**: the hot path from the profile and what changed.
- **What it cost**: memory, binary size, build time, readability, if any moved.
- **What wasn't measured**: other hardware, cold start, battery, large data. Label numbers taken under load as rough.

Failed attempts are worth one line, so nobody tries them again.

## Don't

- Optimize by guess before profiling.
- Fiddle with the measurement system instead of improving perf.
- Run a full suite or profile that overwhelms the machine — scope the run.
- Report gains you didn't measure.

---

Sources: [The Rust Performance Book](https://nnethercote.github.io/perf-book/), [po4yka/rust-skills](https://github.com/po4yka/rust-skills), [Axiom](https://github.com/CharlesWiltgen/Axiom), [Xcode build skills](https://github.com/AvdLee/Xcode-Build-Optimization-Agent-Skill), [livsy90's iOS skills](https://github.com/livsy90/ios-performance-agent-skills), Apple on [launch](https://developer.apple.com/documentation/xcode/reducing-your-app-s-launch-time), [responsiveness](https://developer.apple.com/documentation/xcode/improving-app-responsiveness), the [Metal HUD](https://developer.apple.com/documentation/xcode/monitoring-your-metal-apps-graphics-performance) and [Apple GPUs](https://developer.apple.com/videos/play/wwdc2020/10632/), [WebGPU Fundamentals](https://webgpufundamentals.org/webgpu/lessons/webgpu-timing.html), [Toji](https://toji.dev/webgpu-best-practices/), [TypeGPU](https://docs.swmansion.com/TypeGPU/advanced/timestamp-queries/), [WebKit](https://github.com/WebKit/WebKit/pull/84593), [web.dev](https://web.dev/articles/optimize-inp).
