# ARCHIVED: first version of the pipeline, superseded by scripts/04_process_stats.py (part B).
# Kept for reference only; it is not run and its paths (web/data, mapping/) no longer exist.
"""Correlation between subject scores, per year, for candidates who sat both subjects.

Idea adapted from public Kaggle notebooks on Vietnamese exam scores that plot Mathematics
against Physics and English, or a correlation heatmap of all subjects. Here the result is
aggregated (one coefficient and one count per pair of subjects and year), so it contains
no candidate-level data.

Reads the raw files with the same rules as build_data.py and writes
web/data/correlations.json:
  {"<year>": {"keys": [...], "r": [[...]], "n": [[...]]}, ...}
r is Pearson's correlation over candidates with both scores; pairs with fewer than
MIN_PAIRS such candidates are null.

Usage:  python correlations.py [--data-dir data/raw] [--out web/data] [--years 2024-2026]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

import build_data as bd

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

MIN_PAIRS = 500
# English is a subset of Foreign language, so only Foreign language is kept.
COLUMNS = [c for c in bd.RAW_SUBJECT_COLS]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", type=Path, default=bd.HERE / "data" / "raw")
    ap.add_argument("--out", type=Path, default=bd.HERE / "web" / "data")
    ap.add_argument("--years", default="2024-2026")
    ap.add_argument("--min-pairs", type=int, default=MIN_PAIRS)
    args = ap.parse_args(argv)

    files = bd.find_files(args.data_dir, bd.parse_years(args.years), include_round2=True, include_ct2006=False)
    if not files:
        print(f"No input files in {args.data_dir}")
        return 1
    out = {}
    for year in sorted(files):
        log = {"files": []}
        df = bd.read_year(files[year], log)
        cols = [c for c in COLUMNS if c in df.columns]
        x = df[cols].astype("float64")
        present = x.notna().astype("int64")
        n = present.T @ present  # candidates with both scores
        r = x.corr(method="pearson", min_periods=args.min_pairs)
        keys = [bd.SUBJECTS[c][0] for c in cols]
        r_list = [[None if np.isnan(v) else round(float(v), 4) for v in row] for row in r.values]
        out[str(year)] = {"keys": keys, "r": r_list, "n": n.values.astype(int).tolist()}
        strongest = sorted(((r.iloc[i, j], keys[i], keys[j]) for i in range(len(cols)) for j in range(i + 1, len(cols))
                            if not np.isnan(r.iloc[i, j])), reverse=True)[:5]
        print(year, "strongest:", ", ".join(f"{a}-{b} {v:.2f}" for v, a, b in strongest))
    path = args.out / "correlations.json"
    path.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
