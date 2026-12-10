"""Refuse a commit message that does not follow Conventional Commits.

Usage: `python scripts/check_commit_msg.py <file holding the message>` (run by the commit-msg hook).
"""

import re
import sys
from pathlib import Path

TYPES = (
    "feat",
    "fix",
    "docs",
    "style",
    "refactor",
    "perf",
    "test",
    "build",
    "ci",
    "chore",
    "revert",
)
HEADER = re.compile(rf"^({'|'.join(TYPES)})(\([a-z0-9-]+\))?!?: [a-z0-9].{{0,98}}[^.]$")
# Messages written by git itself, accepted as they are.
GIT_GENERATED = re.compile(r"^(Merge|Revert|fixup!|squash!) ")


def is_valid(message: str) -> bool:
    """Check the first line of a commit message."""
    header = message.strip().splitlines()[0] if message.strip() else ""
    return bool(GIT_GENERATED.match(header) or HEADER.match(header))


def main(argv: list[str]) -> int:
    """Check the message file given as the only argument; return the exit code."""
    if len(argv) != 2:
        print("usage: check_commit_msg.py <message file>", file=sys.stderr)
        return 2
    message = Path(argv[1]).read_text(encoding="utf-8")
    message = "\n".join(line for line in message.splitlines() if not line.startswith("#"))
    if is_valid(message):
        return 0
    print(
        "Commit message refused: use `type(scope): subject` (Conventional Commits),\n"
        f"lowercase, imperative, no trailing period. Types: {', '.join(TYPES)}.",
        file=sys.stderr,
    )
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
