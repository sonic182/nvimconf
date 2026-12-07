---
name: dev-workflow
description: Run the pull-request loop for a code change in any repository, language and forge (GitHub, GitLab or similar), from branch to merge. Build the change test-first on its own branch, open a PR or merge request, get it reviewed by a fresh agent running the `pr-reviewer` skill, fix the findings in at most three review passes, wait for green CI, and merge (or hand the clean PR to the coordinator); stacked PRs merge one at a time. Use when the user asks to develop, review, fix and merge a change or a stack of changes, or to "do the usual flow". It does not review code itself and does not answer human review comments.
---

# Development workflow

Project rules win. First read the repository's agent and contributor
instructions (`AGENTS.md`, `CLAUDE.md`, `CONTRIBUTING.md`, a project workflow
skill) and its CI config; take build, test, branch and merge conventions from
there. Use the forge's CLI (`gh`, `glab`); examples use `gh`. Report each
step to the user in a line or two, in their language.

## The loop

1. **Build** on a branch, test-first (section 1). A PR is about 200–900
   changed lines; smaller only when the change is truly small (a fix, a bump,
   a docs line). Generated output does not count.
2. **Open the PR, then review it** with a fresh `pr-reviewer` agent
   (section 2).
3. **Wait for the review and do nothing else**: no new PR, no stacked work,
   no next item, no branch, no plan. Only watch CI, fix a red check of this
   PR, or merge the base in when it conflicts.
4. **Act on the verdict:**

   | Review result | Next step |
   |---|---|
   | Any Critical or Major | Fix all findings in one batch, push, review again with a new agent. At most **3 review passes**: a Critical or Major still found at the third pass stops the work; report the three passes and ask the user. |
   | Only minors | Fix them, commit, push, wait for green CI, merge. No new review. |
   | Nothing | Merge once CI is green. |

5. **Merge** (section 4), then take the next item, or end.
   - In a coordinated line the coordinator merges: report the clean PR
     (number, head SHA, CI verdict) and wait for its "merged" message.
   - Alone, merge when the user allows it: ask, unless the user already
     allowed merging this work on green CI. An approval for one PR does not
     carry over to another.

A review never waits for CI; only the merge does.

## 1. Build

- One branch and one PR per change, one concern per PR: an unrelated change
  found on the way gets its own PR later. Larger work becomes a sequence of
  PRs, each green and useful alone; the next opens after the previous merges.
- Stacked PRs only when the user asks; each PR holds its own contracts
  (validation, tests, docs, changelog), never deferred to a later PR.
- Work in a separate worktree (`git worktree add ../<repo>-<topic> -b
  <branch> origin/<base>`), never in the user's checkout.
- Write the test first: a behavior fix gets a test that fails without it.
  Few high-value tests over many small ones.
- Run locally only the checks of what you changed; CI runs the full suite.
- A change that must match another system is compared against the real
  reference at a pinned version, running, not by reading its source.
- Go through `pr-reviewer`'s `references/patterns.md` for what the change
  touches, and run its inputs.
- A change to how something is installed, run or named: `git grep -n -i`
  the old terms across docs, README and agent skills.
- CHANGELOG lines go only under the unreleased section; after merging the
  base in, `git diff origin/<base> -- CHANGELOG.md` shows only your lines.
- Commits: a summary line, then short bullets; no attribution lines. Never
  rebase or force-push a branch under review; merge the base in.
- PR body: what changed, why, how it was checked, and which tests ran only
  locally (`gh pr create --base <base> --body-file <file>`).

## 2. Review

Skip the review only for changes that cannot affect code, tests or the build
(metadata, a typo). Every pass is a new agent with none of your context and
exactly this prompt:

```text
Invoke the `pr-reviewer` skill (via the Skill tool) and follow it to review pull request <id> in the repository at <path>. Do not modify local files, switch branches, commit, push, run tests or programs, or post comments. Return the full review report as your final answer.
```

Add "Do a light review." only for docs, a version bump, tests only or
generated output. If `pr-reviewer` is missing, tell the user and stop. Wait
for the completion notice; do not read the transcript or guess the result.

**Large or risky changes** (concurrency, a runtime, untrusted input, auth,
crypto, data migrations): before building, give the author the critic's
checklist (cancel, timeouts, shutdown, races, tests that fail without the
change) and repeat new concurrency tests several times at once. Run one
**security and correctness critic** in parallel with the first review; it
may build and run in a scratch worktree but never edits the branch. Fix both
reports in one batch; that round is pass 1. Only the author measures speed,
with an A/B against the base, and only for a hot path.

When fixing: do not ask which findings to fix. A title or body that no
longer matches the change is a finding. List skipped findings (out of
scope, filed as an issue) in the PR body so the next pass does not raise
them again.

## 3. Wait for CI

Never chain foreground sleeps. With the `watch-ci` skill, make one
background call for the head commit and wait for its notice. Without it, run
one background loop on the head commit's checks; run its query once in the
foreground first, since a query that always prints nothing loops forever:

```bash
sha=$(git rev-parse --short HEAD)
until s=$(gh run list --branch "$(git branch --show-current)" -L 10 \
      --json headSha,status,conclusion \
      -q "[.[] | select(.headSha|startswith(\"$sha\")) | .status + \":\" + .conclusion] | join(\",\")"); \
      [ -n "$s" ] && ! echo "$s" | grep -Eq "queued|in_progress|pending|waiting"; do sleep 30; done; echo "$s"
```

Read a failure's log before blaming the change; rerun a known flaky job once
and say so. A conflicting PR gets no CI runs: check mergeability first.

## 4. Merge

- Merge only the reviewed head (or the minor-fix head), on green CI, with
  the project's merge method (default: a merge commit).
- If the user picks human reviewers instead, add them (`gh pr edit <id>
  --add-reviewer <login>`) and stop.
- Stacks merge bottom-up: retarget the next PR to the base, merge, merge the
  base into the next branch, push, wait for CI, repeat.
- Gate cleanup on the merge (`merge ... || exit 1; cleanup`); never chain it
  with `;`. Deleting a PR's head or base branch closes that PR.
- Then remove the worktree and the branch (local and remote) when it has no
  unpushed commits, and merge the base into any open PR that now conflicts.

## Gotchas

- On a shared machine, cap builds and tests (`systemd-run --user --scope -q
  -p MemoryMax=4G -p MemorySwapMax=0 -- <cmd>`, or the machine's build
  semaphore): one out-of-memory kill can end the session.
- Never wait with `pgrep -f` loops; leave no background process behind. Run
  CI wait loops from the main checkout, not a worktree you will remove.
- "Not mergeable" usually means required checks are still pending.
- For hard platform or library behavior, confirm against primary references
  (vendor docs, upstream issues) and cite the URLs.
