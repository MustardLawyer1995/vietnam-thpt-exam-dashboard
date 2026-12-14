"""Pre-submission check: fails if the report still contains unfinished parts.

Looks for the "……" blanks and the "TO FILL" marker used in docs/final_report.md and for common leftover drafting
notes (TODO, placeholder, "to be added", "[To confirm", lorem ipsum).

Usage:  python scripts/check_submission.py [files...]   (default: docs/final_report.md)
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import config as C

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PATTERNS = [r"……", r"TO FILL", r"\bTODO\b", r"placeholder", r"to be added", r"\[to confirm", r"lorem ipsum", r"\bTBD\b"]


def main(argv: list[str]) -> int:
    files = [Path(a) for a in argv] or [C.DOCS_DIR / "final_report.md"]
    found = 0
    for f in files:
        for i, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            for p in PATTERNS:
                if re.search(p, line, re.IGNORECASE):
                    found += 1
                    print(f"{f.name}:{i}: {line.strip()[:110]}")
                    break
    print(f"\n{found} unfinished line(s)." if found else "No unfinished parts found.")
    return 1 if found else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
