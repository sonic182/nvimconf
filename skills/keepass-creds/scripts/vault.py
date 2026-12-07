#!/usr/bin/env python3
"""Low-risk credential store on a KeePass database, built so secrets never reach stdout."""

import argparse
import os
import secrets
import shutil
import subprocess
import sys
from pathlib import Path

DB = Path(os.environ.get("AGENT_VAULT_DB", "~/.local/share/agent-vault/vault.kdbx")).expanduser()
KEY = Path(os.environ.get("AGENT_VAULT_KEY", "~/.config/agent-vault/vault.key")).expanduser()
REDACTED = b"[REDACTED]"


def die(msg: str, code: int = 1) -> None:
    print(f"vault: {msg}", file=sys.stderr)
    sys.exit(code)


def cli(*args: str, stdin: bytes | None = None, check: bool = True) -> subprocess.CompletedProcess:
    if not shutil.which("keepassxc-cli"):
        die("keepassxc-cli not found; install keepassxc-minimal (Debian) or keepassxc")
    cmd, *rest = args
    proc = subprocess.run(
        ["keepassxc-cli", cmd, "-q", "-k", str(KEY), "--no-password", str(DB), *rest],
        input=stdin or b"",
        capture_output=True,
    )
    if check and proc.returncode != 0:
        die(f"keepassxc-cli {cmd} failed: {proc.stderr.decode(errors='replace').strip()}")
    return proc


def require_db() -> None:
    if not DB.exists() or not KEY.exists():
        die(f"no vault at {DB} (key {KEY}); run: vault.py init")


def exists(name: str) -> bool:
    return cli("show", "-a", "Title", name, check=False).returncode == 0


def fetch(name: str, attribute: str) -> bytes:
    require_db()
    if not exists(name):
        die(f"no entry '{name}'")
    value = cli("show", "-s", "-a", attribute, name).stdout
    return value[:-1] if value.endswith(b"\n") else value


def read_secret_stdin() -> bytes:
    if sys.stdin.isatty():
        die("pipe the secret on stdin, e.g. `some-cmd | vault.py set NAME`")
    data = sys.stdin.buffer.read()
    if data.endswith(b"\n"):
        data = data[:-1]
    if not data:
        die("empty secret on stdin")
    if b"\n" in data:
        die("multi-line secrets are not supported")
    return data


def cmd_init(_: argparse.Namespace) -> None:
    if DB.exists():
        die(f"vault already exists at {DB}")
    KEY.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    DB.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    if not KEY.exists():
        fd = os.open(KEY, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as f:
            f.write(secrets.token_bytes(64))
    proc = subprocess.run(
        ["keepassxc-cli", "db-create", "-q", "--set-key-file", str(KEY), str(DB)],
        capture_output=True,
    )
    if proc.returncode != 0:
        die(f"db-create failed: {proc.stderr.decode(errors='replace').strip()}")
    DB.chmod(0o600)
    print(f"created {DB} (key file {KEY})")


def cmd_ls(_: argparse.Namespace) -> None:
    require_db()
    for line in cli("ls", "-R", "-f").stdout.decode().splitlines():
        if line and not line.endswith("/") and not line.startswith("Recycle Bin/"):
            print(line)


def cmd_info(args: argparse.Namespace) -> None:
    require_db()
    if not exists(args.name):
        die(f"no entry '{args.name}'")
    for attr in ("Title", "UserName", "URL"):
        value = cli("show", "-a", attr, args.name).stdout.decode().strip()
        print(f"{attr}: {value}")


def cmd_set(args: argparse.Namespace) -> None:
    require_db()
    found = exists(args.name)
    opts: list[str] = []
    if args.user is not None:
        opts += ["-u", args.user]
    if args.url is not None:
        opts += ["--url", args.url]
    stdin = None
    if args.generate:
        opts += ["-g", "-L", str(args.length)]
    elif args.keep_secret:
        if not found:
            die(f"no entry '{args.name}' to update")
    else:
        opts.append("-p")
        stdin = read_secret_stdin() + b"\n"
    if not found:
        parts = args.name.strip("/").split("/")[:-1]
        for i in range(1, len(parts) + 1):
            cli("mkdir", "/".join(parts[:i]), check=False)
    cli("edit" if found else "add", *opts, args.name, stdin=stdin)
    print(f"{'updated' if found else 'added'} {args.name}")


def cmd_rm(args: argparse.Namespace) -> None:
    require_db()
    if not exists(args.name):
        die(f"no entry '{args.name}'")
    cli("rm", args.name)
    print(f"removed {args.name}")


def redact(data: bytes, secret: bytes) -> bytes:
    return data.replace(secret, REDACTED) if len(secret) >= 4 else data


def run_child(command: list[str], secret: bytes, env: dict[str, str], stdin: bytes | None) -> None:
    if not command:
        die("missing command: vault.py run|pipe NAME [options] -- CMD ARGS...")
    try:
        proc = subprocess.run(
            command,
            env=env,
            input=stdin,
            stdin=None if stdin is not None else sys.stdin,
            capture_output=True,
        )
    except FileNotFoundError:
        die(f"command not found: {command[0]}", 127)
    sys.stdout.buffer.write(redact(proc.stdout, secret))
    sys.stderr.buffer.write(redact(proc.stderr, secret))
    sys.exit(proc.returncode)


def cmd_run(args: argparse.Namespace) -> None:
    secret = fetch(args.name, "Password")
    env = dict(os.environ, **{args.env: secret.decode()})
    if args.user_env:
        env[args.user_env] = fetch(args.name, "UserName").decode()
    run_child(args.command, secret, env, None)


def cmd_pipe(args: argparse.Namespace) -> None:
    secret = fetch(args.name, "Password")
    run_child(args.command, secret, dict(os.environ), secret + (b"\n" if args.newline else b""))


def main() -> None:
    p = argparse.ArgumentParser(prog="vault.py", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("init", help="create the key file and database").set_defaults(fn=cmd_init)
    sub.add_parser("ls", help="list entry names").set_defaults(fn=cmd_ls)

    s = sub.add_parser("info", help="show title, username and URL (never the secret)")
    s.add_argument("name")
    s.set_defaults(fn=cmd_info)

    s = sub.add_parser("set", help="add or update an entry; secret comes from stdin or --generate")
    s.add_argument("name")
    s.add_argument("--user")
    s.add_argument("--url")
    s.add_argument("--generate", action="store_true")
    s.add_argument("--length", type=int, default=32)
    s.add_argument("--keep-secret", action="store_true", help="update only --user/--url")
    s.set_defaults(fn=cmd_set)

    s = sub.add_parser("rm", help="move an entry to the recycle bin")
    s.add_argument("name")
    s.set_defaults(fn=cmd_rm)

    s = sub.add_parser("run", help="run a command with the secret in an env var")
    s.add_argument("name")
    s.add_argument("--env", default="VAULT_SECRET")
    s.add_argument("--user-env")
    s.set_defaults(fn=cmd_run)

    s = sub.add_parser("pipe", help="run a command with the secret on its stdin")
    s.add_argument("name")
    s.add_argument("--newline", action="store_true")
    s.set_defaults(fn=cmd_pipe)

    argv = sys.argv[1:]
    split = argv.index("--") if "--" in argv else len(argv)
    args = p.parse_args(argv[:split])
    args.command = argv[split + 1 :]
    args.fn(args)


if __name__ == "__main__":
    main()
