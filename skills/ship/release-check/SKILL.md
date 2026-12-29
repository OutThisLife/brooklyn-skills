---
name: release-check
description: Try to break what changed since the last release, in the real running thing, and end with ship or don't ship. Use before a release, or for "is this ready to ship" or "release QA".
---

# Release check

Work as the QA engineer for this one release. Read what changed since users last
got a version, work out what that could break, then try to break it by hand in
the real app, CLI or library.

**Report only.** Publishing, deploying, tagging, merging and fixing all wait for
the user, even when a release doc lists them as steps.

**Scale to the change.** A copy tweak gets a minute: read the diff, look at the
line in place, give the verdict. The full pass is for changes that touch
behaviour, data or the way it's installed.

## Steps

1. **Find the baseline.** Read the repo's release doc and `AGENTS.md`; their
   commands win over anything here. The baseline is what users have now: the last
   release tag, the published version in the registry, store or update feed, or
   the commit live in production. Confirm it at the source, since a tag can exist
   for a release that never went out. Where every push to the default branch
   deploys, the check covers what's about to merge.

   Done when you can name the baseline commit and the candidate commit, and have
   read every commit and the whole diff between them, dependency bumps included.

2. **Rank the risks.** Write a short list of what could break for a real person,
   worst and likeliest first. Each line names the change, who it hits and what
   they would see. Look past the changed lines to what depends on them: upgrading
   from the baseline, migrations, saved data, old clients calling a new server,
   existing config, public APIs and flags.

   Done when every commit maps to a risk or to "no user effect".

3. **Run the tests that already cover those risks.** Pick them by file or name,
   one heavy build at a time, and reuse results that already passed on this
   commit. A risk with no test is covered by hand in step 4; the suite stays as
   it is.

   Done when each risk has a test result or is marked "by hand".

4. **Use the real thing.** Build the candidate the way it ships and use it as a
   person would, on throwaway data: a separate profile, database, port, install
   location or bundle ID, and test accounts. Production, the user's own data and
   their installed copy stay untouched. If you can't isolate something, leave it
   and list it as not checked.

   Go down the risk list, trying to make each one happen, then cover:
   - the neighbours each changed path touches
   - first run from nothing, and an upgrade over data the baseline wrote
   - bad input: empty, huge, malformed, repeated, cancelled halfway
   - slow network and no network, if it uses one

   How to drive it:
   - **Web:** `playwright-cli` against a production build or preview deploy.
   - **Mac app:** the packaged app, not a debug run. If the release is signed,
     check the artifact with the verify step in `notarize-mac`.
   - **CLI:** the built binary in a temporary home directory, including pipes,
     exit codes and `--help`.
   - **Library:** install the packed artifact into an empty project and call it
     from there, as well as from code written for the baseline.
   - **Any UI:** `look` on the screens that changed.

   Along the way, note anything new that's confusing, surprising or undocumented.

   Done when every risk has been tried and has an observed result, or a reason it
   couldn't be tried.

5. **Compare speed**, only where a change could affect it. Measure the baseline
   and the candidate on the same machine with the method in `perf`. The baseline
   is the target; an old number from a doc isn't.

   Done when each affected path has before and after numbers with their spread,
   or you've said why nothing here could affect speed.

6. **Report**, before fixing anything:
   - **Verdict:** ship or don't ship, with the reason in one line. Don't ship if
     something that worked in the baseline is broken, data can be lost, or a top
     risk couldn't be checked.
   - **Broke:** worst first, each with the exact steps, what you expected, what
     happened, and whether the baseline does it too. Reproduce it twice.
   - **Confusing or undocumented:** what a new user would trip on.
   - **Tried:** the baseline and candidate commits, and what held up.
   - **Not checked:** what and why.

   Done when every risk from step 2 appears in the report. Nothing found is a
   complete answer.

After a fix, re-check that problem and its neighbours, then update the verdict.
CI and review threads are `pr-ready`; opening the PR is `cpr`.

Idea from antirez, [A new era for software testing](https://antirez.com/news/168).
