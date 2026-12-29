---
name: visual-verify
description: Check rendered UI against its design, screenshot or before state by looking at the running surface. Use before calling a visual change done, or for "does it match", "compare to the Figma", "check how it looks".
---

# Visual Verify

Never report a visual, layout, or theme change as done based on the diff or a
passing test. Look at the running surface.

## Steps

1. Run the actual surface (dev server, app, TUI/GUI, Storybook — whatever shows
   this UI). Don't start one the user already has running.
2. Screenshot it. If capture is blocked, name the blocker, mark that state
   unverified, and say how to open it.
3. Compare against the reference: the design (Figma/mock), the sibling surface it
   should match, or the before state. Name the specific things you checked
   (color values, spacing, border, active state, contrast).
   For Figma/screenshot matching, follow [Screenshot overlays](references/screenshot-overlays.md)
   using the bundled utility or an existing harness with the same capture contract.
4. If it doesn't match, keep the debug logging and iterate. Only say "done" once
   it visibly matches.
5. Share the clean render and comparison evidence, with the viewport/state,
   measured deltas, approved deviations and unverified states. Keep visual
   parity, functional QA and the user's approval separate.

## Motion, 3D and effects

Read [references/motion-and-3d.md](references/motion-and-3d.md).

## Don't

- Claim a theme/color change works because the token math looks right — verify
  the rendered value.
- Delete instrumentation while the visual is still wrong.
- Trust unit tests as proof a UI renders correctly.
