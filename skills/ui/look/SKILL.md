---
name: look
description: Look at the rendered UI and measure it against its design, reference or before state. Use before calling any visual change done, or for "does it match", "compare to the Figma", "check how it looks".
---

# Look

A visual change is done when you've looked at it running. A diff, the token
math or a passing test doesn't show how it renders.

## Steps

1. Run the actual surface (dev server, app, TUI/GUI, Storybook, whatever shows
   this UI). Use the one the user already has running.
2. List what to check: every state the change touches (hover, focus, pressed,
   open, loading, empty, error, long text), in light and dark, at each size it
   ships at. Screenshot each one. If capture is blocked, name the blocker, mark
   that state unverified, and say how to open it.
3. Compare against the reference: the design (Figma/mock), the sibling surface it
   should match, or the before state. Name the specific things you checked
   (color values, spacing, border, active state, contrast).
   For Figma/screenshot matching, follow [Screenshot overlays](references/screenshot-overlays.md)
   using the bundled utility or an existing harness with the same capture contract.
4. Check alignment and spacing twice: by measurement, then by eye.
   - **Measure** the rendered result: shared edges, gaps, padding, centres,
     baselines, nested radii. Use DOM rects on web, the accessibility or view
     frames in a native app, cell columns in a terminal, or pixels in a
     screenshot. A miss of 1 to 4 px is a bug.
   - **Web pages:** if the [`alignment`](https://github.com/raphaelsalaja/skills)
     skill is installed, evaluate its `measure.js` in the page, with `window.__alignmentOptions = { scale }` set
     to the project's spacing step first. Confirm each finding in a 2x
     screenshot. Skip its HTML report.
   - **By eye** at 1x: optical centring, visual weight, what draws attention first.
5. Watch motion while it runs: play each changed transition at full speed, then
   slowed down, then interrupt and reverse it. Check where it starts, what jumps,
   and reduced motion. A still can't pass an animation.
6. Get fresh eyes, because whoever built it grades it too kindly. Start a new
   read-only agent and give it the request, the reference, the screenshots or
   running surface, and the user's taste skill, if installed. Leave out your
   reasoning and your own verdict. Ask what doesn't match and what looks generic
   or unfinished, worst first, each with where it is and what it should be.
   "Nothing" is a valid answer. Skip this for a change to one value, or when you
   can't start another agent, and say so.
7. If anything is off, keep the debug logging, fix it and capture again. Judge
   the critic's points against the reference and the request, and drop the ones
   that are only its preference. Two rounds of fresh eyes at most. Say
   "done" once every listed state matches or is marked unverified.
8. List the design choices you made that the user didn't ask for, the ones they'd
   notice, each in one line with what else you considered. Leave the list out if
   there are none.
9. Share the clean render and comparison evidence, with the viewport/state,
   measured deltas, approved deviations and unverified states. Keep visual
   parity, functional QA and the user's approval separate.

Films, beat-synced pieces, 3D and postprocessing are checked differently: read
[references/motion-and-3d.md](references/motion-and-3d.md).
