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
6. If anything is off, keep the debug logging, fix it and capture again. Say
   "done" once every listed state matches or is marked unverified.
7. Share the clean render and comparison evidence, with the viewport/state,
   measured deltas, approved deviations and unverified states. Keep visual
   parity, functional QA and the user's approval separate.

Films, beat-synced pieces, 3D and postprocessing are checked differently: read
[references/motion-and-3d.md](references/motion-and-3d.md).
