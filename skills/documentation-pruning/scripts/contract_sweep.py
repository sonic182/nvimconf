#!/usr/bin/env python3
"""List contract sentences of the old docs that the new docs may have lost.

Usage: contract_sweep.py OLD_FILE_OR_DIR NEW_FILE_OR_DIR [THRESHOLD]
Example: contract_sweep.py <(git show main:docs/x.md) docs/x.md
"""
import re
import sys
from pathlib import Path

WORDS = ("does not", "only", "unless", "must", "never", "at most",
         "is an error", "cannot")


def read(arg):
    p = Path(arg)
    if p.is_dir():
        return "\n".join(f.read_text(errors="replace")
                         for f in sorted(p.rglob("*.md")))
    return p.read_text(errors="replace")


def sentences(text):
    text = re.sub(r"\s+", " ", text)
    return [s.strip() for s in re.split(r"(?<=[.!?:;])\s+|\s+-\s+", text)
            if s.strip()]


def triples(text):
    w = re.findall(r"[\w`'.-]+", text.lower())
    return {tuple(w[i:i + 3]) for i in range(len(w) - 2)}


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    old, new = read(sys.argv[1]), read(sys.argv[2])
    threshold = float(sys.argv[3]) if len(sys.argv) > 3 else 0.75
    new_triples = triples(new)
    lost = 0
    for s in sentences(old):
        low = s.lower()
        if not any(re.search(rf"\b{w}\b", low) for w in WORDS):
            continue
        t = triples(s)
        if not t:
            continue
        kept = len(t & new_triples) / len(t)
        if kept < threshold:
            lost += 1
            print(f"{kept:4.0%}  {s}")
    print(f"{lost} sentence(s) to read", file=sys.stderr)


if __name__ == "__main__":
    main()
