"""Step 02 - Inspect the raw files before cleaning them.

For each year: rows, columns, which subjects exist, how many cells are blank (did not sit
the subject), out of range (outside 0-10) or not numeric, the score grid (step between
possible scores), duplicate candidate numbers, and the province codes used. Nothing here
changes the data; step 03 applies the cleaning rules.

The report is written to docs/data_inspection_summary.md. It contains counts only: no
candidate number or any other personal value is printed.

Run from the project root:  python scripts/02_inspect_raw.py
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import config as C

sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def grid_step(values: pd.Series) -> float | None:
    v = np.unique(values.dropna().round(3).values)
    if len(v) < 2:
        return None
    return float(np.round(np.min(np.diff(v)), 3))


def inspect(path: Path) -> tuple[dict, pd.DataFrame]:
    df = pd.read_csv(path, dtype=str, low_memory=False)
    info = {
        "file": path.name,
        "rows": len(df),
        "columns": len(df.columns),
        "duplicate_ids": int(df["SBD"].duplicated().sum()) if "SBD" in df else None,
        "province_codes": int(df["Tinh"].nunique()) if "Tinh" in df else None,
        "personal_columns": [c for c in C.PERSONAL_FIELDS if c in df],
    }
    rows = []
    for col in C.RAW_SUBJECT_COLS:
        if col not in df:
            continue
        raw = df[col].str.strip().replace("", np.nan)
        num = pd.to_numeric(raw, errors="coerce")
        rows.append({
            "subject": C.SUBJECTS[col][0],
            "sat": int(num.notna().sum()),
            "blank_pct": round(100 * raw.isna().mean(), 1),
            "non_numeric": int((raw.notna() & num.isna()).sum()),
            "out_of_range": int(((num < 0) | (num > 10)).sum()),
            "min": num.min(), "max": num.max(),
            "grid_step": grid_step(num[(num >= 0) & (num <= 10)]),
        })
    return info, pd.DataFrame(rows)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", type=Path, default=C.RAW_DIR)
    ap.add_argument("--report", type=Path, default=C.DOCS_DIR / "data_inspection_summary.md")
    args = ap.parse_args(argv)

    files = sorted((p for p in args.data_dir.glob("*.csv") if C.FILE_RE.match(p.name)),
                   key=lambda p: (int(C.FILE_RE.match(p.name).group(1)), p.name))
    if not files:
        print(f"No raw files in {args.data_dir}. Run scripts/01_collect_data.py first.")
        return 1

    out = ["# Data inspection summary", "",
           "Written by `scripts/02_inspect_raw.py` from the raw files in `data/raw/`, before any "
           "cleaning. Counts only: no personal value is shown.", ""]
    for path in files:
        print(f"Inspecting {path.name}")
        info, subjects = inspect(path)
        out += [f"## {path.name}", "",
                f"- Rows: {info['rows']:,}; columns: {info['columns']}",
                f"- Duplicate candidate numbers: {info['duplicate_ids']:,}",
                f"- Distinct province codes: {info['province_codes']}",
                f"- Personal columns present (dropped in step 03, never exported): "
                f"{', '.join(info['personal_columns']) or 'none'}", "",
                subjects.to_markdown(index=False, floatfmt=".2f"), ""]
    out += ["## What step 03 does with this", "",
            "- A blank cell means the candidate did not sit the subject: it stays missing and is never counted as 0.",
            "- Non-numeric and out-of-range cells are set to missing and counted in `data/clean/cleaning_log.json`.",
            "- Duplicate candidate numbers keep their first row.",
            "- Province codes up to 2025 are the 63 pre-merger codes and are mapped to the 34 new provinces.",
            "- `grid_step` is the smallest gap between two scores that occur. It differs by subject and "
            "year, so the dashboard histogram groups scores into bands of 0.5 or 1 point instead "
            "of plotting every possible score.", ""]
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text("\n".join(out), encoding="utf-8")
    print(f"Wrote {args.report}")
    print("Next: python scripts/03_clean_merge.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
