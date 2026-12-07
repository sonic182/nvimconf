---
name: software-design
description: Choose and check code design - where logic lives, module and component interfaces, dependencies, state, error flow, and which design pattern, if any, fits. Use when adding a module, component, type or public function, introducing an abstraction or dependency, refactoring or restructuring code, splitting a large module, or judging a design, including requests framed as KISS, SOLID, DDD (domain-driven design) or hexagonal / ports and adapters, in Agentica, Python, HTML, CSS/Sass, JavaScript/TypeScript or other languages. Not for local bug fixes, formatting and naming style, language syntax, throwaway prototypes or full pull request review.
---

# Software design

The repository's own conventions and instructions win over this skill. Apply
these rules to the code being changed; propose wider restructuring instead of
doing it unasked.

## Rules

1. Name the problem before picking a pattern. With no nameable problem, write
   the plain function.
2. Add an interface, layer or option only when something varies today: a second
   implementation, or a test that has to substitute it.
3. Prefer a small interface that hides a lot of behavior. If removing a module
   would only make code simpler, rather than push its work onto every caller,
   remove it.
4. Pass collaborators in (clock, store, HTTP client) and build them in one place
   near the entry point.
5. Keep decisions in pure code and I/O at the edges. Return values instead of
   mutating arguments or shared state.
6. Give each business rule or piece of state one home, and derive the rest.
   Code that only looks alike but changes for different reasons stays separate.
7. Model alternatives as enums or tagged unions, not boolean flags or magic
   strings, and handle every case.
8. Validate untrusted data where it enters. Report expected failures the
   language's usual way; halt only on bugs.
9. Name modules after the domain. No catch-all `utils`, `helpers` or `common`.
10. Check the standard library, the platform and current dependencies first.
    Ask before adding a dependency.
11. When work crosses layers and the approach is uncertain, get one thin path
    running end to end before widening it.
12. Test behavior through the public interface, so internals can change without
    rewriting tests.

## Refactors

When asked for a refactor, often framed as KISS, SOLID, DDD or hexagonal, map
the request onto the rules above:
- DDD is rules 6 and 9: the code speaks the domain's language, and each rule
  has one home in plain domain types.
- Hexagonal is rules 4 and 5: a pure core, with I/O, devices and frameworks as
  adapters at the edge.
- SOLID and KISS are rules 1 to 3: small interfaces, one reason to change each,
  and no layer that nothing varies.

A refactor changes no behavior. Prove that with the existing tests left
unchanged, plus an output that must stay byte-identical where one exists (a
generated plan, a rendered page, a dump). Keep it a separate change from the
feature it prepares, and move one cohesive piece at a time. When the module is
too big for one reviewable change, move the piece the feature needs first and
list the next splits instead of doing them.

## Per language

- **Agentica**: read the "Design patterns" section of
  `references/language-blocks-results.md` in the `agentica-programming` skill,
  and follow `agentica-code-guidelines` when it is available. Do not carry
  class-based patterns over from other languages.
- **Python**: follow `python-development` when it is available. A function is
  usually enough for a strategy or factory; use `Protocol` for a real seam,
  dataclasses for data and `Enum` with `match` for alternatives.
- **HTML, CSS/Sass, JavaScript/TypeScript**: read
  [references/frontend.md](references/frontend.md).
- **Other languages**: apply the rules with the language's own idioms.

## Before finishing

State in one or two lines which pattern or boundary you chose and the problem it
solves, or that no pattern was needed. When judging existing code, report only
violations that have a concrete cost, with `path:line` and the smallest fix.
