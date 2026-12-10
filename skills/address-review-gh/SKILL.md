---
name: address-review-gh
description: Fetch and address inline PR review comments on the current GitHub pull request by reading the affected files, applying targeted fixes, following project conventions, and summarizing resolved and unresolved items.
---

# Address PR Review Comments

Fetch all inline comments from the current PR, inspect the affected files, and apply each fix carefully and minimally.

## Goal

Resolve actionable inline PR review comments while preserving existing behavior, following project conventions, and avoiding unrelated changes.

## Steps

### 0. Recall what is already known

If the `gmem` CLI is installed, run `GRAPHMEM_SOURCE=agent gmem search "<area>" --limit 5` once on the component or area the PR touches
before reading any file. A reviewer's premise may already have been settled — confirmed or
disproved — in an earlier session.

### 1. Identify the current PR

```bash
gh pr view --json number,headRefName
```

### 2. Fetch all unresolved review threads

```bash
PR=$(gh pr view --json number --jq .number)
REPO=$(gh repo view --json nameWithOwner --jq .nameWithOwner)
gh api graphql --paginate -F owner="${REPO%/*}" -F name="${REPO#*/}" -F pr="$PR" -f query='
query($owner: String!, $name: String!, $pr: Int!, $endCursor: String) {
  repository(owner: $owner, name: $name) {
    pullRequest(number: $pr) {
      reviewThreads(first: 100, after: $endCursor) {
        pageInfo { hasNextPage endCursor }
        nodes {
          isResolved isOutdated path line originalLine
          comments(first: 50) { nodes { author { login } body } }
        }
      }
    }
  }
}' --jq '.data.repository.pullRequest.reviewThreads.nodes[]
  | select(.isResolved | not)
  | {path, line, original_line: .originalLine, outdated: .isOutdated, comments: [.comments.nodes[] | {author: .author.login, body}]}'
```

### 3. Filter and group comments

Based on the languages of the commented files, load the matching `<language>-development` skill if available (e.g. `python-development`, `elixir-development`) before reading or editing code. When the gmem code tools are listed, also load `graphmem:graphmem-code-analysis`.

Resolved threads are already filtered out. An `outdated: true` thread points at code that has since changed, and its `line` may be `null`: locate the code from `original_line` (a line in the commit the comment was made on, not in the current file) and the comment text, then check whether the current code still has the problem instead of skipping it. Ignore threads that no longer apply, then group the rest by file path.

For each affected file:

* `gmem code outline` the file first when the gmem CLI is installed, and read only the symbols enclosing each commented line; read the full file only without them
* Inspect the area around each referenced line
* Apply all relevant fixes in that file together when possible

### 4. Apply each fix

For each comment:

1. Read the enclosing symbol and the code it depends on. Locate definitions in other files with `gmem code find` and read the returned range, not the whole file; find callers and usages with `rg -w` or `ast-grep`
2. Understand the reviewer's intent, not just the literal wording
3. Fix the class of defect, not only the commented line: look for sibling cases of the same problem across the PR's diff (other inputs, other branches, other functions with the same shape) and fix them together
4. Before writing new logic, check whether the codebase already has a helper that does it (a validator, a query, a workflow) and reuse it
5. Apply the smallest change that fixes the whole class
6. Follow the project's UI and code conventions (check if any available skills cover the relevant conventions for this project)
7. Do not refactor unrelated code unless required to address the comment
8. Preserve existing behavior unless the review explicitly asks for a behavior change
9. Add a regression test for each fixed case that fails without the fix

### 5. Validate changes

After editing:

* Re-read the updated sections
* Check for consistency with nearby code
* Ensure imports, aliases, and component usage still make sense
* Check the fix against the PR's other contracts: a new validation must still accept what the PR's own read paths return, and a stricter rule must not reject data the PR deliberately preserves
* Run a lightweight project validation step if it is cheap and obvious

### 6. Report results

Summarize:

* Which files were modified
* What was changed in each file
* Which comments were addressed
* Any comments that could not be resolved automatically because they require product or human judgment

## Discovering Project Patterns

Before applying fixes, look for project-specific conventions by:

* Checking available skills — a project may have a dedicated conventions or language-specific review skill
* Finding existing usage near the affected code: `gmem code find` for the definitions involved, `ast-grep` for call sites and code patterns, `rg` for strings and config

Prefer patterns already established in the project over inventing new ones.

## Guardrails

* Do not modify files that have no review comments unless necessary
* Do not invent fixes for ambiguous comments
* If a comment is unclear, apply only what is strongly supported by the surrounding code
* Prefer minimal diffs that are easy to review
