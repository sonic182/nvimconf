---
name: agy-agent
description: Delegate a coding task to a Google Antigravity CLI (agy) agent on a Gemini 4 model (Neon, Hydrogen, Carbon or the Orchestrator) or a Claude model (Opus or Sonnet 5.5) that runs in the background in its own git worktree and branch, in YOLO mode, and pause, resume, steer, answer or remove it. Use when the user asks to delegate work to Antigravity, agy or a Gemini agent, spawn or run an agy sub-agent, or check, pause, continue, redirect or stop one. Not for Codex agents (codex-agent), the harness's own subagents, or an interactive agy session.
compatibility: Requires the agy CLI (logged in), jq, git, bash and util-linux setsid.
---

# Antigravity (agy) agent

`scripts/agy-agent` runs `agy -p` with `--dangerously-skip-permissions`
(YOLO: every tool call is approved) and `--output-format stream-json`, and
keeps each agent's state in `~/.cache/agy-agent/<name>/`: `meta`,
`prompt.md`, `inbox.md`, `log` (NDJSON of the current run), `log.all` and
`last.md` (its final message). In a git repository it creates the worktree
`~/.cache/agy-agent/<name>/worktree` on a new branch `agy/<name>`, from
`--base` (default `HEAD`), so the user's checkout and uncommitted files stay
untouched.

The script prepends rules to every task: work only in the worktree, commit
there, never push or switch branches, read the inbox after each tool call,
and end with `QUESTION: …` when blocked or `DONE: …` when finished.

The script lives in `scripts/agy-agent`, relative to the folder that holds
this SKILL.md. Set `S` to its absolute path (`S=<skill folder>/scripts/agy-agent`)
for the commands below.

## Pick a model

`--model` takes a family and `--effort low|medium|high|xhigh` picks the
variant (`neon` + `high` → `gemini-4-neon-high`). A full id from `agy models`
is passed through as is. The default is `neon` (or `AGY_AGENT_MODEL`), with
`medium` effort. Treat this as a starting heuristic, not a benchmark:

| Model | Use for |
|---|---|
| `neon` | default for coding tasks |
| `hydrogen` | harder design, debugging or review that needs more reasoning |
| `carbon` | cheap, mechanical work (no `xhigh`) |
| `opus` | Claude Opus 5.5 through agy's own quota (no `xhigh`): hard work when the Gemini quota is low |
| `sonnet` | Claude Sonnet 5.5 through agy's own quota (no `xhigh`): routine coding and reviews |
| `orchestrator`, `orchestrator-neon`, `orchestrator-argon` | broad tasks that agy splits among its own subagents (effort is ignored) |

Use `low`/`medium` for bounded work and `high`/`xhigh` for open-ended work.

Gemini and the Claude models have separate quotas (`agy usage`: a 5-hour and
a weekly limit each). `agy models` lists no GPT model; use the codex-agent
skill for GPT.

## Delegate

1. Pick a short name (`fix-login`), the model and the effort.
2. Write the brief to a temporary file: the goal, the files or area,
   the project rules to follow, the checks to run, and what done looks like.
   The agent knows only this brief and the repository.
3. Start it in the background with the harness's background shell (for
   example Claude Code's Bash `run_in_background`), from the repository or
   with `--repo`:

   ```bash
   $S start fix-login --model neon --effort medium --prompt-file /path/brief.md
   ```

   Do not poll when the harness notifies you of the exit. Without a
   background tool, run `nohup $S start … > out.txt 2>&1 &` and check
   `$S status <name>` later. The command's output is the state (`done`,
   `question`, `paused` or `failed`), the workdir, branch and conversation
   id, and the agent's last message.
4. Treat that message as another model's claim: read the diff
   (`git -C <repo> diff HEAD...agy/<name>`) and run the checks before telling
   the user it works. Bring the work in only as the user decides (merge,
   cherry-pick, or a PR from the branch); never push it on your own.

## Answer a question

State `question` means the turn ended with `QUESTION:`. Ask the user unless
the brief already answers it, then continue in the background:

```bash
$S resume fix-login "Use option B: keep the config default."
```

## Steer while it runs

- `$S say fix-login "Stop touching the controller; only change Indexes."`
  appends to the inbox. The agent reads it after its next tool call, so a
  long single command (a test suite) finishes first.
- To redirect at once: `$S pause fix-login`, then
  `$S resume fix-login "<new direction>"` in the background.

## Pause and continue (soft stop)

`$S pause <name>` interrupts the run and keeps the worktree, branch and
conversation. `$S resume <name>` (in the background) continues the same
conversation; a message replaces the default "continue" one.

## Stop and clean up (hard stop)

`$S stop <name>` kills the run and deletes the worktree, the `agy/<name>`
branch with its unmerged commits, the agy conversation and the state folder.
It cannot be undone: run it only when the user asked to discard the work, or
after the work has been merged or is no longer wanted.

## Inspect

- `$S status` lists every agent with its state, branch and workdir.
- `$S status <name>` shows its settings and last message.
- `$S log <name> [lines]` summarizes the current run: each tool call with
  its arguments, and the result. `--raw` shows the NDJSON; `log.all` keeps
  every run.

## Gotchas

- `start` and `resume` block until the turn ends: always run them in the
  background. `say` and `pause` only work while it runs; `resume` refuses a
  running agent.
- `pause` and `stop` wait for agy to exit, which can take several seconds.
- `--no-worktree` makes the agent work in `--repo` itself, including its
  uncommitted files. Use it only for read-only tasks or a non-git folder.
- agy loads the user's MCP servers and plugins, and has browser, web-search
  and image tools; YOLO approves all of them, and runs any command as the
  user. Keep briefs scoped, and never put secrets in them.
