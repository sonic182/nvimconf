---
name: codex-advisoring
description: Ask Codex for a second opinion in the caller's working directory or resume a prior consultation. Use when the user requests Codex advice or when the calling agent has a concrete unresolved question and permission to consult a stronger model. Skip routine work, implementation delegation, agent management and full PR reviews.
compatibility: Requires Bash and an authenticated Codex CLI with access to the chosen model.
---

# Ask Codex for advice

Keep ownership of the task. Consult Codex when the answer could
change your next step. Respect the caller's delegation and data-sharing
rules. If you are already the advisor, answer directly.

## Frame one question

Give the advisor the goal, constraints, observed evidence and the decision
you need to make. Include only relevant excerpts or file locations.
Distinguish observations from guesses and omit secrets. The advisor
doesn't have the calling harness's conversation.

## Choose context and session

Use the calling harness's actual working directory (Claude Code, Pi, etc.).
If the shell starts elsewhere, set `advisor_cwd` to the absolute path
reported by the harness. Preserve subdirectories and worktrees. Codex can
inspect saved files, including uncommitted changes. Summarize relevant
chat context, unsaved edits and previous command results yourself.

Choose independently of the directory:

- **One question** (default for a standalone decision) — use `--ephemeral`.
- **Ongoing investigation** — use `--json` instead when you expect to
  bring back test results or refine a hypothesis. This saves a Codex session.
- **Follow-up** — resume the specific saved session for this task.

## Ask

Run the setup and the chosen invocation in the same Bash call. Recreate
the setup in fresh shells. Honor any requested model and effort.

```bash
advisor_cwd="$PWD"
advisor=(codex exec --cd "$advisor_cwd" --sandbox read-only --ignore-user-config
  --skip-git-repo-check --model gpt-6.3-astra -c 'model_reasoning_effort="medium"')
```

Replace the example with your question. For a saved session, change
`--ephemeral` to `--json` before sending the first prompt.

```bash
"${advisor[@]}" --ephemeral - <<'ADVICE'
Advise only. Use the supplied facts first. If needed, inspect relevant
local files read-only. Do not edit, run tests, contact external services,
delegate, or invoke another advisor.

We must prevent duplicate jobs across two workers. Both logs show a
successful absence check for the same key before either insert. The
database has no unique constraint. Would a per-process lock suffice,
or should we enforce uniqueness in the database?

Give a concise recommendation, the decisive reason, any assumption
that could change it, and one check I can run to verify it.
ADVICE
```

Read the answer on stdout. In JSONL mode, capture `thread_id` from
`thread.started` and read the final completed `agent_message` item.
Keep the ID and absolute directory together in the caller's task context.

## Resume

Restore the original `advisor_cwd` before building the array and set
`thread_id` to the captured UUID. Avoid `--last` because other harnesses
may be running concurrently. Send only the new evidence and question.

```bash
"${advisor[@]}" resume "${thread_id:?Missing advisor session ID}" - <<'ADVICE'
Advice only, same read-only constraints. We found two existing rows
with the same key. How does that change the migration order?
ADVICE
```

If the directory or checkout changed, reassess whether the previous
context still applies. If the ID is unavailable or the first call was
ephemeral, start fresh with a short recap.

If the call fails or returns no answer, report the limitation and continue
independently where possible. Keep the read-only sandbox in place.

## Decide

Check the recommendation against the actual code, constraints and evidence.
Run the relevant check yourself when authorized. If the advice conflicts
with observed behavior, resolve the discrepancy before relying on it.
For advice-only requests, return the recommendation and remaining
uncertainty without implementing it. Otherwise resume the original task.
