On-demand reference for `pr-reviewer`. Read this when the PR is primarily Elixir/Phoenix. Use CI results for format, lint, type, compiler and call-graph checks; do not run them locally.

### Context to gather

- LiveView and components: parent LiveViews, nested components, `.heex` templates, slots; where a changed component is rendered (`gmem code find NAME --kind component` or `"slot"`); `mount/3`, `handle_params/3`, `apply_action/3`, `handle_event/3`, `handle_info/2`; `push_patch` / `push_navigate` flows.
- Auth: router pipelines, session, CSRF, secure headers; `on_mount` hooks and policy modules; authorization on mount **and** on every event; where the tenant comes from (session or `on_mount` is trusted; a URL param or event payload is attacker-controlled).
- Data: contexts, schemas, changesets, migrations; preloads, joins, filters, pagination; tenant scoping in the context, not per call site; transaction boundaries.
- Frontend: JS hooks and event payload shapes; form validation.

### Plug parsers

Review the values the parsers actually produce:

- Read the endpoint's `Plug.Parsers` and list every enabled parser and passed content type.
- `body_params` shapes: JSON objects are maps, a top-level JSON array is wrapped in `"_json"`, URL-encoded bodies are maps, multipart may hold `%Plug.Upload{}` structs.
- Code that re-encodes a consumed body keeps content type and shape together; never run a bang encoder over parser output that may hold structs.
- Unsupported methods and media types on a public route return a controlled 4xx.
- One regression test per parser shape involved in a bug, upload-shaped multipart included.

### Config per environment

Trace `config/config.exs`, the env files, `config/runtime.exs` (it runs in every environment unless inside `config_env()`), env vars and release overrides. Record the effective value for dev, test and prod before calling a key absent or unsafe. Runtime inspection (Tidewave `project_eval`) helps, paired with the source.

### LiveView checklist

- Assigns: nil or unset after navigation; unbounded growth or large structs; keys that differ across branches; secrets or PII that need not live in the socket.
- Events: changed names still emitted by templates or JS; idempotent where needed; errors shown, not swallowed; every event acting on a resource id re-checks authorization (the client can send any id).
- Navigation: `live_action` routes match `handle_params` / `apply_action`; patch and navigate keep state consistent.
- PubSub: topics scoped to the tenant (`"feed:#{org_id}"`) and derived from the session, never from a param.

### Multi-tenancy (cross-customer access)

- Every read and write of tenant data is scoped by the tenant key. `Repo.get(Resource, id)` with no tenant filter is an IDOR. Scope first, then fetch:
  ```elixir
  def get_invoice!(%Scope{org_id: org_id}, id) do
    Invoice |> where([i], i.org_id == ^org_id) |> Repo.get!(id)
  end
  ```
- Scoping lives in the context or a shared query helper.
- Aggregates, counts and reports are scoped too; preloads and joins do not pull another tenant's rows.
- Prefix tenancy (Triplex, Ecto `prefix:`): the prefix is set on every query, in tasks and `handle_info` too.
- Background jobs (`Task.async`, Oban, `handle_info`) carry the tenant explicitly.
- A test shows tenant A cannot read or change tenant B's resource; for a new tenant-scoped endpoint its absence is at least Major.

### Security footguns

- `String.to_atom/1` or `:erlang.binary_to_term/1` on user input (atom exhaustion, unsafe terms).
- `cast/3` with fields the form does not own (`role`, `org_id`, `admin`).
- `raw/1` or HEEx built from user strings (XSS).
- Secrets or PII in logs, `inspect` or assigns; secret fields use `redact: true`.
- `fragment(...)` or raw SQL that interpolates input.
- Multi-step writes outside `Ecto.Multi` / `Repo.transaction`.

### Migrations and deploys

Old and new code share the database during a rolling deploy:

- Indexes on big tables are created `concurrently` (with `@disable_ddl_transaction` and `@disable_migration_lock`).
- `NOT NULL` with a default or a backfill on a large table: add nullable, backfill out of band, then constrain.
- Dropping or renaming what running code reads is sequenced across releases.
- The migration is reversible, or says why not.

### Dead code and docs

Flag in changed code: unused functions, attributes, `alias` / `import` / `require` / `use`; commented-out blocks; unreachable clauses; `handle_event` clauses for events no longer emitted, assigns nothing renders, routes with no path; permanently-off flags; TODOs the change resolved. A function can be reached through `apply/3`, a behaviour, a macro, config or a public API: give the evidence and ask before recommending deletion.

New public modules and functions have `@moduledoc` / `@doc`; new features appear in the project's docs (missing is minor).
