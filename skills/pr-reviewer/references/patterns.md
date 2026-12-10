# Patterns that cost a Major before

Each row once cost a Major. Reviewers check the sections the diff touches;
authors run the inputs before the PR and report each result.

## Safety checks (allow-lists, sandboxes, approvals, permissions)

- An allow-list names what is allowed (exact options, real paths) and a
  default branch refuses; a safety or purity analysis counts a default arm
  as an effect. A rule with no negative test is a finding.
- Try the bypasses: abbreviated long options (`--comp`), aliases, options
  that run a program (`git -c alias`, `make --eval`, `git rebase --exec`),
  redirections (`echo x >> ~/.bashrc`), `./x`, `a/../x`, globs, a symlink
  out of the folder, another tool that reads the same file, tool config that
  runs code (git hooks, `core.fsmonitor`).
- A prefix grant ("always allow `git status *`") is safe only for programs
  that cannot run code or write files through arguments. Never build a
  security list from a table made for another purpose.
- A rule stored from user text is stored literally, not as a pattern.
- With last-match-wins, a lower-trust source (project config) may only add
  deny, never ask or allow. Project config never expands the user's
  environment (`${VAR}`), and a project item never takes a user item's name.
- Shell command matching has three results: Matched, Uncleared, Clear. What
  the parser cannot fully see is Uncleared. Rows: `bash < x`, `sh script`,
  wrappers and interpreters, a path prefix or options before the name,
  nested `eval` / `sh -c`, multi-line commands, a leading `NAME=value`,
  oversize input. A "clear" flag is only as good as its generator.
- Removing a validator: list what it refused and keep a test row for each.
- Paths compare as resolved real paths, never as text.
- A command run without asking, in a user folder, must not execute that
  folder's config; prefer tools that read none (`rg --files`).
- An approval prompt fed typing that contains the key, and a pasted control
  byte.

## Child processes and signals

- Own process group, killed on stop, timeout, crash and every exit path;
  environment built from an empty set plus a kept list.
- A child started by an actor is owned by the actor whose stop reaps it;
  check every send to an actor that may have stopped.
- Before signalling a pid read from a file, prove its identity (lock held,
  start time, environment); never act on a file an ownership check refused.
- A shell wrapper without `exec` forwards signals; exit 141 only when stdout
  is a pipe.

## Hostile input and public APIs

- Decoded numbers checked for negative and overflow
  (`len > max - held`, not `held + len > max`).
- Text put into a prompt, markup or terminal is escaped (closing tags,
  control and escape bytes). Secrets are redacted on parsed events, also
  when split across stream chunks or JSON-escaped.
- A hand-written parser of untrusted input: case-fold letters only, never
  punctuation; time it on 100 KB hostile input; fuzz with the whole ASCII
  range plus non-ASCII.
- A public struct a caller can build by hand is validated whole at the
  boundary: every parallel array's length, index ranges, order, and the tie
  to the data it describes. Each check has a negative test.
- A fast path that assumes a normalized form (lowercase headers) normalizes
  at every entry point, with a test through each one.
- Every bound the runtime enforces (a channel capacity) is validated before
  it reaches an actor; one bad option must not crash a shared actor.
- A malformed optional setting warns and falls back; it never stops a server.

## Unbounded work

- Every loop ends on a repeated or empty cursor; a budget bounds time, not
  only a count; nesting does not multiply cost; no rebuild per step.
- Concurrency is bounded per target (host, provider), not per message; a
  slow plug-in cannot starve the core or hold shared slots.
- A cap covers every kind and is checked before encoding or expansion. With
  precedence plus a cap, cap the higher tiers first, then add the lower tier
  if there is room; test exactly at the cap.
- A reply that grows with history (list, export, log) has a total size
  budget, a linear build and a server-side deadline; test thousands of items.
- A skip or scan inside an actor's hot path gets a scale test.
- Pool or background work whose length scales with input checks a stop flag
  per block, and on a stop cleans up and never commits.
- Never truncate silently: fail with a named reason.

## Atomicity, state and timing

- "All or nothing" survives a failure midway (no partial files or dirs,
  modes restored); a test makes it fail midway. Replace a file with an
  atomic rename-over, never remove + rename.
- Mark state done only after success.
- A network call on a start path has a timeout; shared state is read once
  (no check then act); a flag is read after the owner or lock check;
  what stays fixed for a turn (tool list, cache prefix) is fixed at its
  start; an async callback checks it still belongs to the current selection.
- Claim a key before starting a singleton (no ping, then create); reset
  shared tables when the owner is gone, not on a timeout.
- A setting that can change at runtime: list every value copied from it at
  startup, and test a change followed by new work.
- A reload swaps state first and tears down the old one outside the actor
  that answers lookups; reloads are serialized.
- A stop that cascades to actors that report back suppresses their wake-ups
  in the core; test with the naive, documented consumer.
- A snapshot plus an event replay must not overlap.
- Leases and locks: a lease covers one attempt; a cancelled holder cannot
  block others (owner ticket plus lease); a late release by an old holder
  does not free the new owner's lock; use a monotonic clock.
- Queues: a queue that skips items per key keeps per-key FIFO
  (`[a1, b1, a2]`); waiter bookkeeping is tested with several waiters, a
  stale front entry and a caller that gave up; lazy deletion stores a version
  per key.
- Entering a state: the rule covers every path into it (create, move, bulk,
  a flag on the container).
- State is kept explicitly, never derived by scanning free text.

## Credentials and protocols

- Signed or opaque data goes back unchanged.
- A token refresh keys on the token that just failed; a side request (quota
  polling) never renews the shared login on a 401.
- Behavior routed by model or provider: list every path that builds a client
  (turns, compaction, sub-agents) and test each. External endpoints come from
  the catalog or the docs, not assumption.
- Money and limits: no overlapping rules; values from a catalog or config are
  bounded.

## UI

- A confirmation takes only its own keys, never typed text or a paste.
- A picker never acts on the default first row for a state-changing command;
  an exact typed value wins over a prefix or label match; the selection and
  scroll reset when the query changes.
- A new key is checked against tmux, readline, the editor and existing
  bindings; key handlers yield while the user types; hints follow the mode.
- A new screen area lets a drag in progress through; a scrolling list keeps
  the cursor in view. Test more items than rows and a narrow width.
- Content larger than the screen does not crash; drawing errors are shown.
- A terminal hand-off keeps the modes saved before the first init; its test
  child changes the tty modes.

## Errors, names and contracts

- A change to a shared error mapping (errno to kind) lists every caller whose
  kind changes and is marked breaking.
- The same OS failure through every function that can hit it gives the same
  kind and code; a wrapped error keeps kind, code and cause.
- A rename or reserved name: the old text is gone from code, docs, site and
  agent skills (`rg` it); user types with the same name still work.
- An exemption ("a self-read is a use") follows the data flow, not
  co-occurrence in one expression; implement the issue's reason, not its
  literal wording. Negative tests put the trigger and the name in the same
  expression, unrelated.
- Claims in docs, the changelog or the PR body (data path, dtype, "no copy",
  "non-blocking") match the code path actually taken.

## Syntax and compilers

- A new form crossed with every other form (piped, trailing block, named
  arguments, module alias, imported module, lambda, `case` guard).
- Every place that builds, rebuilds or reads a node (parser paths, rewrites,
  walks, formatter round trip, inference, lint, queries) carries the new
  field or is proved not to need it.
- Argument mapping: defaults, a function argument last and not last, a name
  also given by position, evaluation order with side effects.
- A visibility rule: both directions between a file and its inner modules,
  another file, and a re-export.
- A fix that skips work: a bad twin with a real problem inside the skipped
  region; shadowed names keyed by definition, not by name.
- Flow analysis: path facts only for locals whose address is never taken;
  two locks of one class are never "the same lock"; at a limit it gives up
  loudly.
- tree-sitter scanners: after `lexer->mark_end`, look ahead only with
  `advance(lexer, false)`. Corpus tests compare trees, not ranges: test the
  token before a comment, trailing blanks, CRLF and EOF without a newline.

## Builds, caches, CI and releases

- One start split in two (compile, then run): every flag and env var reaches
  both. A version gate answers before a newer key.
- A cache key covers every input the build reads, included files outside the
  folder too; change each input and check the entry is not reused.
- A stamp-file rule depends on its inputs and its outputs.
- Release and publish workflows: write permission only on the publish job,
  `persist-credentials: false`, third-party actions pinned by SHA, an
  existing release asset must match the committed record; test the exact
  uploaded artifact.
- Gate scripts use `pipefail`, check `command -v` per tool, require
  non-empty results, and have a negative test.
- A path gate, filter or "already tested" check fails toward running more:
  prefer an exclude list to an include list (a new file runs the job); a
  lookup in a step (`gh api`) treats any error, timeout or rate limit as "not
  done" and never aborts a `bash -e` step; an unknown or empty input selects
  everything. Test that a failed lookup runs everything.
- A workflow survives "re-run all jobs": an artifact upload of a fixed name
  allows overwrite, and no step fails on a second attempt.
- Native code: run CI's exact compile command; declare real library types or
  include the header; measure tolerances on the library version CI installs.
- A change that adds first-start build time checks every startup timeout.

## Performance claims

- A perf fix measures what it claims: expose the metric and assert it.
- A change to code shared with the default path is checked for memory
  lifetime and peak, not only values.
- Wall-time misses: compare instruction counts first to tell cost from code
  layout.
- A memory or cache feature: a short benchmark hides retention. Run a long,
  hard input that keeps a small live set while allocating a lot (a loop that
  carries state and keeps one small value per round) and check that RSS or
  heap in use stays flat. Docs promise no bound the code lacks.
- A trace or measurement tool of a concurrent runtime: try several threads or
  schedulers; refuse or warn when its numbers stop meaning anything.
- A benchmark against a release builds the comparison binary the way the
  release is built (static or system libraries, same flags); otherwise the gap
  is the build, not the code.

## Tests that test nothing

- Each guard has a test that fails without it (flip it and run).
- A new test carries the skips and guards its neighbours use for the
  project's other builds (sanitizer, no-GC, TSan); check which suites run the
  module under which binary.
- No test passes by a skip, as root or on empty input; a test that cannot
  run without its hardware prints a visible skip, and the PR says which
  tests ran only locally.
- An event-order test asserts the full sequence around the new event, not a
  filtered subset. Handlers guarded by name get one test per exact pattern.
- Fixtures are real data or a true subset; heuristics over logs or
  transcripts are checked against the real corpus, every entry shape.
- Differential tests draw mostly valid values, then mutate one field; check
  both valid and invalid counts are well above zero.
- Every safety claim and every validation branch has a test that reaches it;
  a removed invariant has a replacement.
