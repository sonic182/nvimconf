# Frontend design

Follow the project's framework, component and styling conventions first.

## HTML

- Use the element that already has the behavior (`button`, `a`, `form`,
  `dialog`, `details`) before rebuilding it with `div` and scripts.
- Structure markup by meaning; do not add wrappers that carry no layout or
  semantic job.

## CSS and Sass

- Keep specificity low and flat: single classes, shallow nesting, no ID
  selectors or `!important` to win a fight.
- A component owns its internal styles; its parent owns its position and outer
  spacing.
- Give repeated colors, spacing and type sizes one home as tokens. Use custom
  properties for values that change at runtime or by theme.
- In Sass, use `@use` and `@forward`, not `@import`. Add a mixin or function
  only for a rule that really repeats.
- Solve presentation in CSS before reaching for JavaScript.

## JavaScript and TypeScript

- Prefer functions and plain objects; compose instead of inheriting.
- Keep state transitions and calculations free of DOM, network and storage
  access.
- Store the minimum state and derive the rest. Keep it as close to its users as
  possible; add a global store only when distant parts share it.
- Represent async and UI states as one tagged union (`idle`, `loading`,
  `ready`, `failed`), not independent booleans.
- TypeScript types vanish at runtime: parse API responses, URL parameters and
  stored data at the boundary.
- Split a component when it has a second reason to change, not at a line count.
