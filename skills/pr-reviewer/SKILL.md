---
name: pr-reviewer
description: Review pull requests for behavioral bugs, security risks, and regression risk, driving the investigation with the gmem code CLI (gmem code diff, outline, find, imports) when installed, and otherwise, or where those tools cannot see, with ast-grep, rg and sed/git show. Applies language-specific checks for Python, Elixir/Phoenix, PHP/Slim/Blade, Rust, and a generic checklist otherwise. Use whenever asked to review a PR or diff, even if the user just says "review this PR" or "look at this diff".
license: MIT
compatibility: expects git CLI and repository access; uses the gmem CLI (`gmem code ...`, `gmem search`) when installed, with ast-grep, rg and sed as fallbacks; optionally uses gh CLI for PR and issue context
metadata:
  workflow: github-pr-review
---

## What I do

Review a PR for **behavior changes**, not nits: hidden bugs, regressions, auth and cross-tenant (IDOR) gaps, concurrency, persistence, performance, dead code the change leaves, unsafe migrations. Read only the symbols the PR touches.

Not for: formatting or lint-only changes, or product and design requests.

The review reads code; it runs nothing (no tests, builds, servers or browsers) and posts nothing on GitHub unless the user asks. A suspicion that needs a run is reported with the concrete input, for the author to prove.

## Tool ladder (stop at the first that answers)

| Need | First | Fallback |
| --- | --- | --- |
| What changed, by symbol | `gmem code diff origin/<base> <sha>` | `git diff --stat` + `git diff <base>...HEAD` |
| Shape of a changed file | `gmem code outline <file>` (`--depth 0/1` for big files) | `rg -n '^\s*(def|defp|defmodule|class|fn|function)' <file>` |
| Where X is defined | `gmem code find X` (`--kind` to narrow) | `ast-grep`, then `rg -nw X` |
| What a file imports | `gmem code imports <file>` | `rg -n '^\s*(import|alias|use|require|from|#include)' <file>` |
| Who calls X | `ast-grep` | `rg -nw X` |
| Plain text (config, CSS, msgids) | `rg` | none |
| A symbol's body | its `start-end` range (`sed -n 'S,Ep'`) | whole file only if tiny |
| A deleted symbol | `git show <base>:<path> \| sed -n 'S,Ep'` | the `git diff` hunk |

Every `gmem code` command takes `--root <checkout>` and `--format json`. They index definitions and imports, never usages: never conclude "unused" from them. Without `gmem` (`command -v gmem`), or for an unsupported language, use the fallback and say so in the Summary. Use `ast-grep` only when installed; load the `ast-grep-find` skill before the first call when it exists.

## Depth: light or full

Full is the default. Do a **light** review when the caller asks, or when the whole PR is docs or a changelog, a version or pin bump, tests only, generated or formatter output (with its command in the PR body), or under about 150 changed lines with no new logic; say so in the Summary.

A light review reads the diff and the PR body: project rules, base and CI (steps 1–2); the PR does what its body says and nothing else; generated output matches its command (sample about ten hunks); a renamed or removed public name has no references left; the project's rules for the touched files. Skip steps 5–8.

Stop and report "needs a full review" as soon as you find a Critical or Major, new logic, a changed public API or data shape, auth, a migration, concurrency or untrusted input.

## Workflow

1. **Recall and rules.** If `gmem` is installed, run `GRAPHMEM_SOURCE=agent gmem search "<component>" --limit 5 --format json` once, naming the component; a weak result means nothing is known. Read `AGENTS.md` / `CLAUDE.md` from the root down to the touched folders; turn their MUST / DO NOT rules into a checklist for the new behavior only. Do not run the commands they describe.
2. **Base and context.** Base is the PR's own base (`gh pr view --json number,title,body,baseRefName,statusCheckRollup,url`); for a stacked PR that is a feature branch. Without a PR try `origin/main`, then `origin/master`, else ask. `git fetch origin`; compare with `origin/<base>`. Read linked issues. Check CI; if missing, pending or red, go on and say so.
3. **Tree at the PR head.** `gmem code outline/find/imports` read the working tree. Confirm `git rev-parse HEAD` is the head and the touched files have no local edits. Otherwise use a worktree at the head (pass it as `--root`), or, when you may not switch, read from git (`git diff <base>...<sha>`, `git show <sha>:<path>`) and say so.
4. **Map with `gmem code diff origin/<base> <sha>`** (it reads git, so it needs no checkout of the head). `+`/`-`/`~` per symbol; a rename is `-` plus `+`. A `~` on a whole module, a `partial` file, skipped files, templates, styles and translations: read the `git diff` hunks. A surprising merge base means a wrong base. Cross-check `git diff --stat` so no file is missed. Skip regenerated output (goldens, lock files, built assets) unless the caller asks; read the tool that writes it and check no hand-written fixture was weakened.
5. **Read what changed**: each `+`/`~` range; for `-`, the base version, and whether dropping it was meant.
6. **Resolve callees**: `gmem code find` each helper, schema or component the change depends on; `gmem code imports` when new imports appear. Several matches are an ambiguity to resolve by path.
7. **Callers and orphans** (`ast-grep` / `rg`): every caller of a changed signature or return shape; zero references left to a removed name (config, templates, JS, tests); orphaned styles, ids and msgids; new events, routes, jobs or hooks are emitted or registered. Map the input boundary (methods, content types, parsers), config per environment, and where the tenant comes from. Malformed public input must fail in a controlled way. State any assumption you could not confirm.
8. **Deep dive**: read [references/patterns.md](references/patterns.md) for the kinds of change the diff touches, and the language reference: `.py` [python](references/python.md); `.ex`/`.exs`/`.heex` [elixir](references/elixir.md); `.rs` [rust](references/rust.md); else [generic](references/generic.md).

## Review dimensions

Correctness; security (authz, injection, deserialization, path traversal, SSRF, secrets, tenant isolation); performance (N+1, blocking I/O, duplicate remote calls); tests (happy path, auth failures, error paths, a test for each behavior change); architecture; docs; project instructions.

- **Scope**: one PR, one concern. An unrelated change (a removed limit, a drive-by refactor) is a finding: it goes in its own PR.
- **Proof**: a change that claims no behavior change shows a differential run; one that must match another system compares against the real reference at a pinned version; the author reports surviving mutants. A missing proof is a finding, minor unless the risk is high.
- **Stale text**: a PR that changes how something is installed, run or named leaves no old instructions in docs, README or agent skills.
- A title or body that no longer matches the change is a finding.

## Output

Write in the user's language:

1. Summary: what changed; verdict **ship** (nothing to fix), **ship with minors** (only minors), **needs work** (any Critical or Major) or **blocked**; CI status; project-rule compliance; tools that fell back.
2. Critical Issues
3. Major Concerns
4. Minor Suggestions
5. Questions (only to unblock)

Each issue: file and line, what is wrong, a concrete failing input, why it matters, a concrete fix, severity.

- Line numbers come from tool or `git diff` output, never invented; else anchor to a function name.
- Cross-boundary data exposure, broken authorization and destructive migrations are **critical** unless context proves otherwise.
- Dead code: cite the search that shows it unreachable and ask before recommending deletion (metaprogramming, behaviours and config hide callers).

## Gotchas

- A `gmem code find` match can lag a file changed after indexing; `outline` and `imports` re-index first. An empty result is not proof of absence; confirm with `rg`.
- `gmem code outline` pages with `--limit` / `--offset` on very large files.
- SCSS, EEx and some templates are `partial`; `.po`, JSON, YAML and Markdown are never outlined: use `git diff` and `rg`.

## Tone

Direct but kind; impact over nitpicks. When context is missing, state the assumption and ask for the file.
