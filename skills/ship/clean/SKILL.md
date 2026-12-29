---
name: clean
description: >-
  Polish your own diff by hand with KISS/DRY and local style — the pre-handoff
  pass, not a test run and not a subagent sweep. Use for /clean, "clean it up",
  "tidy this", and automatically before creating, updating, or automerging a PR
  or moving to the next one.
---

# Clean

KISS/DRY and copy the local code style. Be elitist, shorthand, clever, concise,
efficient, and elegant.

**"Clean" means polishing the code — it does NOT mean running the test suite,
tsc, or lint as the task.** Run a check only if it's genuinely needed to confirm
the polish is safe.

Clean is a standalone pass, not just a pre-PR step — run it whenever things get
messy, including mid-work. Also run it automatically before any PR handoff
(creating, updating, automerging, or moving to the next PR) without being told
each time.

## Do

1. **Re-read the whole diff**, uncommitted and untracked files included:
   `git diff $(git merge-base <base> HEAD)` and `git status`.
2. **Delete first.** Dead code, debug logging, unused exports and parameters,
   options nobody passes, tests that only restate the code. The best line is
   the one that's gone.
3. **Reuse.** For every new helper, type, constant or style, search the repo,
   its dependencies and the platform for one that exists. Extend it; don't
   write a parallel one.
4. **Fix the shape.** The same logic twice becomes one function. The same
   `switch` twice becomes one map. A pile of flags becomes one state. A wrapper
   that only forwards goes. Nested conditionals become early returns. Side
   effects move to the edges. If a fix is a special case, find the general rule.
5. **Make it fast where it's free.** No work repeated in a loop or a render, no
   N+1 calls, no awaiting in sequence what can run together, no copying or
   allocating on a hot path, no listener or timer left behind. Anything that
   needs measuring is `perf`.
6. **Match the neighbours**: names, imports, file layout, comment density.
   Comments give the constraint in one line, two at most: no history, issue
   numbers or narration.
7. **Refactor forward.** A migration lands whole: every caller moved, and the
   old path, its fallback, its shims and its tests deleted in the same change.
   If it's too big for one pass, fan it out and land it complete; never ship
   "the rest still go the old way".
8. **Read it once more as a stranger.** If a line needs explaining, rename or
   restructure it. Stop when another pass would only move things around.

Behaviour stays the same: outputs, errors, ordering. Never trim validation at a
trust boundary, data-loss protection, security checks or accessibility to make
code shorter. Clear beats clever when they disagree.

UI work: only after they like the UI. Reuse the app's primitives, and follow the
user's UI or taste skill, if installed.

## Don't

- Run the test suite / tsc / lint just because you were told to "clean"
- Unrelated refactors
- New abstractions with one caller
- Scope creep dressed up as cleanup
- Leave the old way beside the new one: a fallback, a compatibility layer, a
  deprecated twin, or "migrated later"
