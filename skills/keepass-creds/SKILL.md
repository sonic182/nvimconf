---
name: keepass-creds
description: Store, list, update, delete and use low-risk credentials (API tokens, test-account passwords) in the agent's own KeePass database without the secret ever entering the agent's context - secrets go in through a pipe and come out only as a child command's env var or stdin. Use when a task needs to save a credential for later, or run a command that needs one already saved. Not for high-risk secrets (banking, primary accounts, production root keys), not for the user's personal KeePass databases, and not for reading or showing a secret to anyone.
compatibility: Needs python3 (standard library) and keepassxc-cli (Debian package keepassxc-minimal or keepassxc).
---

# KeePass credentials for the agent

`scripts/vault.py` is a small create/read/update/delete tool over a KeePass database opened with a key file.
Nothing it prints contains a secret: `run` and `pipe` hand the secret to a
child process and replace any copy of it in the child's output with
`[REDACTED]`.

| What | Default | Override |
| --- | --- | --- |
| Database | `~/.local/share/agent-vault/vault.kdbx` | `AGENT_VAULT_DB` |
| Key file (master key) | `~/.config/agent-vault/vault.key` | `AGENT_VAULT_KEY` |

## Hard rules

- Never `cat`, `Read`, `head`, `base64`, `xxd` or otherwise open the key
  file or the database, and never call `keepassxc-cli` directly. Use only
  `vault.py`.
- Never write a secret literally in a command (`printf 'hunter2' | ...`).
  Pipe it from where it comes from: a file the user names, a command that
  prints it, or `--generate`.
- In `run`/`pipe`, never use a child command that prints its environment
  or echoes the secret (`env`, `printenv`, `set -x`, `curl -v`). Redaction
  catches only the exact secret: base64, URL-encoded or hashed copies get
  through.
- Store only what the user agreed is low-risk. If you are unsure, ask.

## Commands

```bash
V=skills/keepass-creds/scripts/vault.py   # path relative to the skills root

$V init                                   # once: random 64-byte key file + empty db (0600)
$V ls                                     # entry names, one per line
$V info NAME                              # Title, UserName, URL only

some-cmd-printing-token | $V set NAME [--user U] [--url URL]   # add or rotate
$V set NAME < /path/the/user/gave                              # from a file
$V set NAME --generate [--length 32] [--user U]                # new random secret
$V set NAME --url URL --keep-secret                            # metadata only
$V rm NAME                                                     # to the recycle bin

$V run NAME [--env VAR] [--user-env UVAR] -- CMD ARGS...   # secret in $VAR (default VAULT_SECRET)
$V pipe NAME [--newline] -- CMD ARGS...                    # secret on CMD's stdin
```

`NAME` can hold a group path (`github/ci-token`); missing groups are created.
Secrets are a single line; one trailing newline on stdin is dropped.
`run` and `pipe` return the child's exit code. A secret inside a shell
string needs `sh -c` with single quotes, so the variable expands in the
child and not in the agent's shell:

```bash
$V run github/ci-token --env GH_TOKEN -- gh api user
$V run api/svc --env TOK -- sh -c 'curl -sf -H "Authorization: Bearer $TOK" https://api.example/me'
$V pipe docker/registry -- docker login -u bot --password-stdin registry.example
$V run docker/registry --env P --user-env U -- sh -c 'printf %s "$P" | docker login -u "$U" --password-stdin registry.example'
```

## When something fails

- `no vault at ...`: run `init` once, and only if the user wants a new vault.
  Never re-create one over a missing key file: that would lose every entry.
- `no entry 'X'`: check the name with `ls`.
- `empty secret on stdin`: the source command printed nothing. Fix the
  source instead of typing the value.
- The child failed: read its redacted stderr. Do not rerun it with verbose or
  debug flags that could print the secret.
