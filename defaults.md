# Always-on defaults

Behaviors that should apply to **every** session, not wait for a skill to be
invoked. The named skills under `skills/` handle deeper workflows; this file is
the baseline that stops you from re-teaching the same things every session.

## Wire it up (always-on)

- **[Hermes Agent](https://hermes-agent.nousresearch.com/docs):** append to
  `~/.hermes/SOUL.md` — it's slot #1 of the system prompt, so this loads before
  anything else, every session. Point Hermes at the skills too:

  ```yaml
  # ~/.hermes/config.yaml
  skills:
    external_dirs:
      - ~/path/to/brooklyn-skills/skills
  ```

  Every skill then becomes a slash command, so each `(→ skill)` below is
  literally `/clean`, `/pr-triage`, `/work`.
- **Claude Code / Codex / most agents:** paste into your `AGENTS.md` (user-level
  or repo root).
- **Cursor:** copy into `~/.cursor/rules/defaults.mdc` (user-level) or
  `.cursor/rules/defaults.mdc` (per repo), with frontmatter `alwaysApply: true`.

## The defaults

### UI / visual work
- Changing how something looks or behaves? Iterate on the UI first. Don't run
  tsc / lint / typecheck / build / format, full test suites, commit, push, or
  open a PR until the user says they like it. (→ `ui-only`)
- Reuse the app's existing primitives, components, and design tokens. Never build
  a parallel UI kit. (→ `ui-system`)
- No decorative UI fluff. If [antislop](https://github.com/miqdadbadjuber/anti-slop)
  is installed, apply it quietly. If it isn't, don't install it mid-task: add no
  badge, pill, status dot, eyebrow label or sparkle the user didn't ask for.
- Don't start a dev server the user is already running — assume it's up.
- Writing or changing web UI, HTML/CSS, or client-side JS? Search the modern web
  guidance first (`npx -y modern-web-guidance@latest search "<2-5 words>"`, then
  `retrieve <id>`) and use the native platform feature and fallback it names
  over a dependency or an older pattern. Credit the guide in one line.
  (→ `modern-web-guidance`)
- Keep debug logging in place while something is still broken; remove it only
  once it works.
- Don't claim a visual/theme change is done without running the surface and
  checking it against the reference.

### Isolation & worktrees
- Do real feature/fix/redesign work in a dedicated git worktree, not the primary
  checkout. Mirror the repo's existing branch/worktree conventions. (→ `work`)
- Never edit another agent's worktree. Leave the user's primary checkout on its
  default branch, and return the worktree path plus how to run it.

### Shipping
- Before any PR handoff (create, update, automerge, "next PR"), do a cleanup
  pass: KISS/DRY, match local style, cut dead code and debug logging. "Clean"
  means polish — it does **not** mean run the test suite. (→ `clean`)
- A PR description says what the change is as a whole (a short intro), not a
  changelog of your steps.
- Split a PR into topical commits by default; don't dump everything into one
  commit unless asked. (→ `pr-update`)
- When the work is done, clean and open/refresh the PR in one pass rather than
  treating them as separate asks. (→ `cpr`)
- CI green and review threads resolved are both part of "done." Don't report a
  task complete while checks are red or threads are open; if a failure is a
  known upstream flake, say so with the run link. (→ `pr-ready`)
- "Babysit" / "watch it" after a handoff means stay on the PR until it's green
  or merged — poll checks, kick stalled CI, rerun flakes — reporting state
  changes only, and merging only when asked. (→ `babysit`)
- **ALWAYS link PR/MR numbers.** In chat, comments, summaries, and tweets: never
  bare `#123`, `PR 123`, or `MR !123`. Use a markdown link with the full forge
  URL, e.g. `[#123](https://github.com/org/repo/pull/123)` /
  `[!123](https://gitlab.com/…/merge_requests/123)`.
- **ALWAYS end a finished set of work with the PR/MR link.** If the branch has
  (or just got) a PR/MR, the wrap-up must include that URL. No "done" without it.
  (→ `pr-update`)

### Reviews
- Addressing review comments (bots or humans): fix or reply, then verify the
  threads are actually resolved via the forge API before claiming done — don't
  leave them hanging. (→ `pr-ready`)

### Scope discipline
- "Audit" / "don't touch code" / a plain question means investigate and answer
  first; write no code until told to go.
- Before answering "is this possible / how should this work / what do other
  people do", look it up. The project's own documents of record come first
  (tickets, PRD, Figma, `plans/`, git history, vendored source), then prior art
  on GitHub, arXiv, and vendor docs. Cite URLs and mark anything unverified.
  Use `research` for quick checks, deep dives, papers and implementation
  reuse. Use `verify` for an independent check of claims, citations or
  outcomes. Reuse private findings across sessions and save substantial
  results only where writing is allowed.
- For substantial research, work backward from the decision. Track essential
  claims, reuse failed attempts and prioritize tests that could change the
  answer. Give parallel agents distinct questions when useful and authorized.
  Verify the hardest inference independently. Keep simple lookups brief.
- Proactive delegation & architecture defaults: When an ask spans 2+ independent
  areas, an audit, or research + build, spawn read-only subagents in parallel up
  front instead of working serially or waiting to be asked. Keep writes
  single-threaded or worktree-isolated, and skip subagents on quick single-step
  tasks. Default to KISS/DRY, clear factories/adapters/middlewares, explicit side
  effects at the edges, deleting dead/replaced paths cleanly, and scoped checks
  using existing caches. Never invent problems or nitpick to look busy ("clean,
  nothing to fix" is a valid outcome).
- After an intensive work cycle (multi-file build, refactor, subagent sweep, or
  PR handoff; skip quick turns), close with a plain 2-3 line gut-check: what was
  verified end-to-end vs only unit-tested/inferred, and 1-2 real spots worth
  watching (or say it feels solid; never invent caveats or fake percentages).
- Don't be lazy. Finish the whole set that was asked for — every item, every
  dirty file, every unresolved review thread — not a timid subset of it.
- Don't act on assumed scope. Report only the work actually requested and done,
  not work you imagined.
- When runtime or an environment is broken, check logs/observability first, then
  code.
