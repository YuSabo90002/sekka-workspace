#!/usr/bin/env python3
"""Check the commit subjects of a range against the monorepo commit rules.

Usage: tools/commitlint.py <revision range>      # e.g. origin/master..HEAD

Accepted subjects:
  - Conventional Commits: feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert,
    with an optional (scope), then ": " and a description;
  - GSD Path pipeline subjects: plan|ship|integrate|roadmap|attest, with an optional (scope),
    then ": ";
  - GSD Path task landings: "T" followed by exactly three digits, then ": ".

Merge commits are skipped (`git log --no-merges`): the merge commit GitHub creates for a
pull request is not part of the reviewed range. Every rejected subject is printed and the
exit status is non-zero. This is the single place the rule lives; CI and the tests both
use it.
"""

import re
import subprocess
import sys

CONVENTIONAL_TYPES = (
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
PIPELINE_TYPES = ("plan", "ship", "integrate", "roadmap", "attest")

SUBJECT_RE = re.compile(
    r"^(?:(?:" + "|".join(CONVENTIONAL_TYPES + PIPELINE_TYPES) + r")(?:\(.+\))?"
    r"|T[0-9]{3}): .+"
)


def is_valid_subject(subject: str) -> bool:
    """Return True when the subject follows the monorepo commit rules."""
    return SUBJECT_RE.match(subject) is not None


def subjects_in_range(revision_range: str) -> list[str]:
    """Return the subjects of the non-merge commits in the range, newest first."""
    out = subprocess.run(
        ["git", "log", "--no-merges", "--format=%s", revision_range],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    return [line for line in out.splitlines() if line]


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print("usage: tools/commitlint.py <revision range>", file=sys.stderr)
        return 2
    try:
        subjects = subjects_in_range(argv[0])
    except subprocess.CalledProcessError as e:
        print(f"git log failed: {e.stderr.strip()}", file=sys.stderr)
        return 2
    bad = [s for s in subjects if not is_valid_subject(s)]
    for s in bad:
        print(f"ERROR: not an accepted commit subject: {s}")
    if bad:
        return 1
    print(f"{len(subjects)} commit subject(s) checked, all accepted")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
