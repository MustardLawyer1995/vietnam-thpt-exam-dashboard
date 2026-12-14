"""Step 05 - Export the files the dashboard reads into data/dashboard/.

Copies the compact JSON (and the two CSVs offered for download) from data/processed/ and
checks, once more, that no personal field made it into an exported file. Large or
analysis-only files (analysis_*.csv) stay in data/processed/.

Run after 04_process_stats.py:  python scripts/05_export_dashboard.py
"""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

import config as C

sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", type=Path, default=C.PROCESSED_DIR)
    ap.add_argument("--out", type=Path, default=C.DASHBOARD_DIR)
    args = ap.parse_args(argv)

    missing = [name for name in C.DASHBOARD_FILES if not (args.src / name).exists()]
    if missing:
        print(f"Missing in {args.src}: {', '.join(missing)}. Run steps 03 and 04 first.")
        return 1

    for name in C.DASHBOARD_FILES:
        dest = args.out / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(args.src / name, dest)

    leaks = []
    for f in args.out.rglob("*"):
        if f.is_file():
            text = f.read_text(encoding="utf-8-sig")
            leaks += [f"{f.name}: {field}" for field in C.PERSONAL_FIELDS if f'"{field}"' in text
                      or f"{field}," in text.split("\n", 1)[0]]
    if leaks:
        print("Personal field found in an export:", "; ".join(leaks))
        return 1

    for f in sorted(args.out.rglob("*")):
        if f.is_file():
            print(f"{f.relative_to(args.out).as_posix():<24} {f.stat().st_size / 1024:8.1f} KB")
    print("Next: python scripts/verify.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
