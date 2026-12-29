# Brooklyn's skills

Portable `SKILL.md` packages for coding agents. There are no harness-specific
commands, hooks, adapters, or setup scripts.

## Use

Give your agent this repository:

```text
https://github.com/OutThisLife/brooklyn-skills
```

Then ask it to install one skill, a few named skills, or all of them in the
location its harness expects. For example:

```text
Install the pr-triage and pr-ready skills from this repository.
```

The agent should copy each requested `skills/<group>/<name>/` directory as a complete
unit so references and bundled resources remain intact.

The skills that write PR text, comments or posts finish with
[`humanizer`](https://github.com/blader/humanizer), which isn't copied here.
Install it alongside them:

```bash
npx skills add blader/humanizer
```

On [Hermes Agent](https://hermes-agent.nousresearch.com/docs) you can skip
copying entirely — clone the repo and point at it, so `git pull` is the update
path and every skill shows up as a slash command:

```yaml
# ~/.hermes/config.yaml
skills:
  external_dirs:
    - ~/path/to/brooklyn-skills/skills
```

## Example prompts

Just name the skill in the sentence. The description in each `SKILL.md` is what
the agent matches against, so `/clean`, `clean`, and "clean it up" all land on
the same skill. The leading slash is only shorthand — nothing here depends on
your agent supporting slash commands.

```text
lets /work on the retry backoff for the upload queue
please /clean your work and then /pr-update
/cpr — same thing in one pass, ends on the PR link
/pr-ready — CI is red and Copilot left three threads
/babysit it to green — watch CI, rerun the flake, ping me on changes
/audit-only: why does the session cache miss on cold start?
/ui-only while we get the settings panel looking right, then /visual-verify
/engraved-figures — turn this material into a monochrome scientific plate
/modern-web-guidance before this dialog — native platform patterns first, with fallbacks
/research how others resume interrupted uploads, including code we can reuse
/research what changed since our last literature review on agent memory
/verify whether the cited experiments actually support this conclusion
/shop-board dollskill xs, xxs, cutie stuff only — the whole store as one picking board
/list-open-work — my open MRs/PRs in this repo, with tickets
/triage <issues> — investigate against main, deduplicate, and give a verdict
/triage <issues> fix and ship — consolidate related fixes into a maintainer PR
```

Chaining them in one message is the normal case: the first skill does the work
and the later ones pick up its output. A few pair up so often that `defaults.md`
runs them without being asked, like `clean` before any PR handoff.

`triage` is agent- and repository-independent. Install its whole directory,
including `references/batches.md`. Its fix-and-ship path uses the companion
skills `work`, `cpr`, `clean`, `pr-update`, `pr-ready`, `humanizer`, `ui-only`,
and `ui-system`; include those when installing it on its own. It discovers the
target repository's test runner rather than assuming one project's commands.
During authorized fix-and-ship work, low-risk PRs are set to rebase auto-merge
when opened. Changes with plausible UI/UX, feature, or core regressions stay
manual; existing checks and review requirements still apply.

## Research and verification

[`research`](skills/think/research/SKILL.md) handles quick lookups, literature
reviews, implementation reuse and evidence checks in one workflow.
[`verify`](skills/think/verify/SKILL.md) also works independently for a claim,
citation or observable software outcome. Install the complete skill directories.

The optional [paper lookup](skills/think/research/references/papers.md) queries
arXiv, OpenAlex and Crossref from the CLI or a read-only local MCP server.
Use native web and forge search or [Exa](https://exa.ai/mcp) for public
prior art. The [private library](skills/think/research/references/memory.md) stores
Markdown outside the repository. No account is required for the bundled CLI.

## Always-on defaults

`defaults.md` is a small set of baseline behaviors meant to be **always loaded**,
not invoked. It's harness-agnostic: append it to `~/.hermes/SOUL.md`
([Hermes Agent](https://hermes-agent.nousresearch.com/docs)), your `AGENTS.md`
(Claude Code, Codex, and most other agents), or `~/.cursor/rules/defaults.mdc`
(Cursor, with `alwaysApply: true`). The skills handle the deeper workflows it
points to.

## Contents

- `ship/` (from a fresh worktree to a merged PR and the post about it): [`work`](skills/ship/work/SKILL.md), [`clean`](skills/ship/clean/SKILL.md), [`cpr`](skills/ship/cpr/SKILL.md), [`pr-update`](skills/ship/pr-update/SKILL.md), [`pr-ready`](skills/ship/pr-ready/SKILL.md), [`babysit`](skills/ship/babysit/SKILL.md), [`stacked-pr`](skills/ship/stacked-pr/SKILL.md), [`ticket-ship`](skills/ship/ticket-ship/SKILL.md), [`list-open-work`](skills/ship/list-open-work/SKILL.md), [`draft-tweet`](skills/ship/draft-tweet/SKILL.md)
- `maintain/` (other people's issues and PRs): [`triage`](skills/maintain/triage/SKILL.md), [`pr-triage`](skills/maintain/pr-triage/SKILL.md)
- `ui/` (building and checking interfaces): [`ui-only`](skills/ui/ui-only/SKILL.md), [`ui-system`](skills/ui/ui-system/SKILL.md), [`visual-verify`](skills/ui/visual-verify/SKILL.md), [`modern-web-guidance`](skills/ui/modern-web-guidance/SKILL.md)
- `art/` (figures): [`engraved-figures`](skills/art/engraved-figures/SKILL.md)
- `think/` (understanding, looking things up, checking): [`intent-first`](skills/think/intent-first/SKILL.md), [`research`](skills/think/research/SKILL.md), [`verify`](skills/think/verify/SKILL.md), [`audit-only`](skills/think/audit-only/SKILL.md)
- `system/` (speed, debugging, the Mac itself): [`perf`](skills/system/perf/SKILL.md), [`runtime-debug`](skills/system/runtime-debug/SKILL.md), [`free-disk-space`](skills/system/free-disk-space/SKILL.md), [`notarize-mac`](skills/system/notarize-mac/SKILL.md)
- `shopping/` (browsing stores): [`shop-board`](skills/shopping/shop-board/SKILL.md)

The folders are only for browsing. Every skill keeps its own name, and `npx skills add OutThisLife/brooklyn-skills --skill <name>` finds it either way.

- `skills/` — portable `SKILL.md` packages, invoked on demand
- `defaults.md` — always-on baseline behaviors

No commands, hooks, editor settings, secrets, or machine state are included.

## Related workflows

Personal setup notes (git worktree cleanup, scheduled prune, disk tips) live in
the **[BB Workflows](https://gist.github.com/OutThisLife/69e87de53bb37ff85387cb120632f255)** gist:

| File | Contents |
| --- | --- |
| [main.md](https://gist.github.com/OutThisLife/69e87de53bb37ff85387cb120632f255#file-main-md) | Index |
| [general.md](https://gist.github.com/OutThisLife/69e87de53bb37ff85387cb120632f255#file-general-md) | git-gtr + shared cleanup (cross-platform) |
| [mac.md](https://gist.github.com/OutThisLife/69e87de53bb37ff85387cb120632f255#file-mac-md) | macOS install, zsh helper, LaunchAgent |
| [windows.md](https://gist.github.com/OutThisLife/69e87de53bb37ff85387cb120632f255#file-windows-md) | Windows 11 install, Task Scheduler |

MIT licensed, except `skills/ui/modern-web-guidance`, which is the
[GoogleChrome/modern-web-guidance](https://github.com/GoogleChrome/modern-web-guidance)
skill copied unmodified under Apache-2.0 (license in that directory). Its guides
come from the `modern-web-guidance` npm CLI at run time, so only `SKILL.md` needs
refreshing when upstream changes the workflow.
