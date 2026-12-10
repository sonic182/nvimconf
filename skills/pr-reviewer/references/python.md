On-demand reference for `pr-reviewer`. Read this when the PR is primarily Python.

### Context to gather

- Importers of a changed module: `gmem code find NAME --kind import` bounds the blast radius; find the callers with `ast-grep`.
- Web and API: routes and handler wiring, request validation and response schemas, error mapping and status codes.
- Auth: middleware, dependencies and decorators; permission checks on read and write paths; secrets and trust boundaries.
- Data: models, migrations, repositories; transactions, locking, idempotency, retries; indexes for new access patterns.
- Async and background work: blocking calls in async handlers; cancellation, timeouts and retries; duplicate processing in workers.
- Packaging: dependency and Python version changes, env var defaults, rollout risk.

### Checklist

- API: schemas stay compatible; validation is strict at trust boundaries; error responses stable.
- Data: transaction scope covers multi-write flows; read-modify-write races; migrations safe for rolling deploys.
- Async: no blocking DB, HTTP or file call inside `async def` without offloading; timeouts and cancellation handled; shared mutable state guarded.
- Security: auth on every sensitive action; no unsafe `eval`, dynamic import or deserialization; no secrets in logs or responses.
- Reliability: retries idempotent and bounded; exceptions keep observability and the right status; cache updates follow the source of truth.
- Typing: `typing`, pydantic, dataclass and schema drift; runtime validation.
- Docs: new user-facing features or endpoints appear in the project's docs system (missing is minor).
