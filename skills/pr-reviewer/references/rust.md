On-demand reference for `pr-reviewer`. Read this when the PR is primarily Rust. Use CI results for format, lint, build, test and supply-chain checks; do not run them locally.

### Context to gather

- Importers of a changed module: `gmem code find NAME --kind import` bounds the blast radius; find the callers with `ast-grep`.
- Errors: error types (`thiserror`, `anyhow`, enums); whether `?` keeps enough context (which id or request failed).
- Panics: every `unwrap()`, `expect()`, `panic!()` and indexing (`v[i]`, `map[&k]`) outside tests: impossible, or reachable from external input or concurrent change? A comment claiming an invariant is not the type system enforcing it.
- Unsafe and FFI: each `unsafe` block has a true `// SAFETY:` invariant at the call site; raw pointers, `transmute`, `MaybeUninit`; FFI signatures match the C ABI; `unsafe impl Send/Sync` is really upheld; could a safe API do it?
- Concurrency: lock scope and order across call sites; a guard held across `.await` or a blocking call.
- Async: blocking calls (`std::fs`, `thread::sleep`, CPU loops, blocking drivers) in `async fn` without `spawn_blocking`; what partial effects remain if the future is dropped; a dropped `JoinHandle` loses panics and errors.
- Data (`rusqlite`, `sqlx`, `diesel`): rolling-deploy migration safety, FK cascades, transactions around multi-step writes (and a loop of single writes that should be one), the project's scoping model.
- Dependencies: new crates (maintenance, their own `unsafe`, MSRV); `Cargo.lock` consistent; feature flag effects; `pub` widening that is not required.

### Checklist

- Errors: a `?` in a batch loop that aborts everything where continue-and-report fits the feature; `_ => {}` arms that swallow a case.
- Integer arithmetic on unbounded or hostile input uses `checked_*` / `saturating_*` / `wrapping_*` on purpose (debug panics, release wraps).
- A mid-operation failure leaves store, files and locks consistent, or the PR says it is out of scope.
- A single-process code path that assumes no concurrent writer: is that true in production?
- `.clone()` on a hot path where a reference or `Cow` would do; `Rc<RefCell<_>>` where the type system could hold the invariant.
- Layering: new logic does not bypass the project's service layer to reach storage or transport; a trait or generic with one implementation is premature unless a real test seam needs it.
- Tests: integration tests at the CLI or service boundary, unit tests for pure logic; a fix's test reaches the failure path.
- Docs: new CLI commands, config keys or public API appear in README, `docs/` or doc comments (missing is minor).
