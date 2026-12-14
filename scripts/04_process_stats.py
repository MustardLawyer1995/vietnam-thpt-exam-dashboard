"""Step 04 - Statistics on top of the cleaned aggregates.

Part A (robustness) reads data/processed/summary.csv and data/processed/hist/<year>.json and
writes data/processed/analysis.json and data/processed/analysis_*.csv with:

1. Ranking sensitivity: do provinces rank the same under the mean, the median, the share
   scoring 8 or more and the share scoring below 5? (Spearman rank correlation, overlap of
   the top 5 and bottom 5.)
2. Ranking stability over time: Spearman correlation of province rankings between
   consecutive years, using standardised scores so that a harder exam in one year does
   not move every province at once.
3. Distribution shift: how far the national score distribution of each subject moved
   between years (Wasserstein-1 distance in points, and the Kolmogorov-Smirnov statistic).
4. Precision: the 95% confidence half-width of each provincial mean (1.96 * sd / sqrt(n)),
   and the provinces whose mean is not distinguishable from the national mean.

Part B (correlations) reads the raw files again, with the cleaning rules of step 03, and
writes data/processed/correlations.json: one Pearson coefficient and one count per pair of
subjects and year, over candidates who sat both subjects. The idea is adapted from public
Kaggle notebooks that plot Mathematics against Physics and English, or a heatmap of all
subjects. The output is aggregated, so it contains no candidate-level data. Pairs with fewer
than config.MIN_PAIRS_FOR_CORR candidates are null.

Usage:  python scripts/04_process_stats.py [--min-n 300] [--skip-correlations]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import importlib

import numpy as np
import pandas as pd

import config as C

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

METRICS = {"mean": 1, "median": 1, "pct_ge8": 1, "pct_lt5": -1}  # sign: higher is better
MIN_N_FOR_RANKING = C.MIN_N_FOR_RANKING  # candidates needed in every province to rank a subject


def spearman(a: pd.Series, b: pd.Series) -> float:
    return float(a.rank().corr(b.rank()))


def ranking_sensitivity(summary: pd.DataFrame) -> pd.DataFrame:
    rows = []
    p34 = summary[(summary.level == "P34") & (summary.kind == "subject")]
    for (year, key), g in p34.groupby(["year", "key"]):
        if len(g) < 34 or g.n.min() < MIN_N_FOR_RANKING:
            continue
        g = g.set_index("code")
        signed = {m: g[m] * s for m, s in METRICS.items()}
        top = lambda s: set(s.nlargest(5).index)  # noqa: E731
        bottom = lambda s: set(s.nsmallest(5).index)  # noqa: E731
        for m in ("median", "pct_ge8", "pct_lt5"):
            rows.append({
                "year": year, "key": key, "label": g.label.iloc[0], "compared_with": m,
                "spearman": round(spearman(signed["mean"], signed[m]), 4),
                "top5_overlap": len(top(signed["mean"]) & top(signed[m])),
                "bottom5_overlap": len(bottom(signed["mean"]) & bottom(signed[m])),
            })
    return pd.DataFrame(rows)


def ranking_stability(summary: pd.DataFrame) -> pd.DataFrame:
    """Province rankings by z = (province mean - national mean) / national sd."""
    sub = summary[summary.kind == "subject"]
    nat = sub[sub.level == "VN"].set_index(["year", "key"])[["mean", "std"]].add_suffix("_vn")
    p34 = sub[sub.level == "P34"].join(nat, on=["year", "key"])
    p34 = p34.assign(z=(p34["mean"] - p34["mean_vn"]) / p34["std_vn"])
    years = sorted(p34.year.unique())
    rows = []
    for key, g in p34.groupby("key"):
        for y0, y1 in zip(years, years[1:]):
            a = g[g.year == y0].set_index("code")
            b = g[g.year == y1].set_index("code")
            common = a.index.intersection(b.index)
            if len(common) < 34 or min(a.n.min(), b.n.min()) < MIN_N_FOR_RANKING:
                continue
            za, zb = a.loc[common, "z"], b.loc[common, "z"]
            moves = (za.rank(ascending=False) - zb.rank(ascending=False))
            rows.append({
                "key": key, "label": a.label.iloc[0], "from": int(y0), "to": int(y1),
                "spearman": round(spearman(za, zb), 4),
                "max_rise": int(moves.max()), "max_rise_code": int(moves.idxmax()),
                "max_fall": int(-moves.min()), "max_fall_code": int(moves.idxmin()),
            })
    return pd.DataFrame(rows)


def to_dist(pairs) -> pd.Series:
    s = pd.Series({float(k): float(v) for k, v in pairs}).sort_index()
    return s / s.sum()


def wasserstein(p: pd.Series, q: pd.Series) -> float:
    grid = np.union1d(p.index.values, q.index.values)
    cp = p.reindex(grid, fill_value=0).cumsum().values
    cq = q.reindex(grid, fill_value=0).cumsum().values
    return float(np.sum(np.abs(cp - cq)[:-1] * np.diff(grid)))


def ks(p: pd.Series, q: pd.Series) -> float:
    grid = np.union1d(p.index.values, q.index.values)
    return float(np.max(np.abs(p.reindex(grid, fill_value=0).cumsum().values
                               - q.reindex(grid, fill_value=0).cumsum().values)))


def distribution_shift(hists: dict[int, dict], labels: dict[str, str]) -> pd.DataFrame:
    years = sorted(hists)
    rows = []
    for y0, y1 in zip(years, years[1:]):
        for key in sorted(set(hists[y0]["subjects"]) & set(hists[y1]["subjects"])):
            a, b = hists[y0]["subjects"][key].get("VN"), hists[y1]["subjects"][key].get("VN")
            if not a or not b:
                continue
            p, q = to_dist(a), to_dist(b)
            mean_p, mean_q = float((p.index * p).sum()), float((q.index * q).sum())
            rows.append({
                "key": key, "label": labels.get(key, key), "from": y0, "to": y1,
                "mean_from": round(mean_p, 3), "mean_to": round(mean_q, 3),
                "wasserstein": round(wasserstein(p, q), 3), "ks": round(ks(p, q), 3),
            })
    return pd.DataFrame(rows).sort_values(["from", "wasserstein"], ascending=[True, False])


def precision(summary: pd.DataFrame) -> pd.DataFrame:
    sub = summary[summary.kind == "subject"]
    nat = sub[sub.level == "VN"].set_index(["year", "key"])["mean"].rename("mean_vn")
    p34 = sub[sub.level == "P34"].join(nat, on=["year", "key"])
    half = 1.96 * p34["std"] / np.sqrt(p34["n"])
    out = p34.assign(ci_half=half.round(4),
                     not_distinguishable=((p34["mean"] - p34["mean_vn"]).abs() <= half))
    return out[["year", "key", "code", "name", "n", "mean", "mean_vn", "ci_half", "not_distinguishable"]]


def correlations(data_dir: Path, years: set[int], min_pairs: int) -> dict:
    """Pearson r and pair counts between subjects, per year (Part B)."""
    clean = importlib.import_module("03_clean_merge")  # same reading rules as step 03
    files = clean.find_files(data_dir, years, include_round2=True, include_ct2006=False)
    out = {}
    for year in sorted(files):
        df = clean.read_year(files[year], {"files": []})
        # English is a subset of Foreign language, so only Foreign language is kept.
        cols = [c for c in C.RAW_SUBJECT_COLS if c in df.columns]
        x = df[cols].astype("float64")
        present = x.notna().astype("int64")
        n = present.T @ present  # candidates with both scores
        r = x.corr(method="pearson", min_periods=min_pairs)
        keys = [C.SUBJECTS[c][0] for c in cols]
        r_list = [[None if np.isnan(v) else round(float(v), 4) for v in row] for row in r.values]
        out[str(year)] = {"keys": keys, "r": r_list, "n": n.values.astype(int).tolist()}
        strongest = sorted(((r.iloc[i, j], keys[i], keys[j]) for i in range(len(cols))
                            for j in range(i + 1, len(cols)) if not np.isnan(r.iloc[i, j])),
                           reverse=True)[:5]
        print(year, "strongest correlations:", ", ".join(f"{a}-{b} {v:.2f}" for v, a, b in strongest))
        del df, x
    return out


def main(argv=None) -> int:
    global MIN_N_FOR_RANKING
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=C.PROCESSED_DIR)
    ap.add_argument("--data-dir", type=Path, default=C.RAW_DIR, help="raw files, for Part B")
    ap.add_argument("--years", default=C.DEFAULT_YEARS)
    ap.add_argument("--min-n", type=int, default=MIN_N_FOR_RANKING,
                    help="minimum candidates per province for a subject to be ranked")
    ap.add_argument("--min-pairs", type=int, default=C.MIN_PAIRS_FOR_CORR)
    ap.add_argument("--skip-correlations", action="store_true")
    args = ap.parse_args(argv)
    MIN_N_FOR_RANKING = args.min_n
    data = Path(args.data)

    summary = pd.read_csv(data / "summary.csv")
    summary["code"] = summary["code"].astype(str)
    p = summary.level == "P34"
    summary.loc[p, "code"] = summary.loc[p, "code"].astype(float).astype(int).astype(str)
    hists = {int(f.stem): json.loads(f.read_text(encoding="utf-8")) for f in sorted((data / "hist").glob("*.json"))}
    labels = dict(summary[["key", "label"]].drop_duplicates().values)

    sens = ranking_sensitivity(summary)
    stab = ranking_stability(summary.assign(code=summary.code))
    shift = distribution_shift(hists, labels)
    prec = precision(summary)

    names = dict(summary.loc[p, ["code", "name"]].drop_duplicates().values)
    for col in ("max_rise_code", "max_fall_code") if not stab.empty else ():
        stab[col.replace("_code", "_name")] = stab[col].astype(str).map(names)

    sens.to_csv(data / "analysis_ranking_sensitivity.csv", index=False)
    stab.to_csv(data / "analysis_ranking_stability.csv", index=False)
    shift.to_csv(data / "analysis_distribution_shift.csv", index=False)
    prec.to_csv(data / "analysis_precision.csv", index=False)

    out = {
        "notes": [
            "Rankings use the 34 new provinces and subjects with at least "
            f"{MIN_N_FOR_RANKING} candidates in every province.",
            "Ranking stability compares standardised scores z = (province mean - national mean) / national sd.",
            "Distribution shift uses the national score distribution; Wasserstein-1 is in score points.",
            "ci_half is the half-width of a normal-approximation 95% confidence interval for a provincial mean.",
        ],
        "ranking_sensitivity": sens.to_dict("records"),
        "ranking_stability": stab.to_dict("records"),
        "distribution_shift": shift.to_dict("records"),
        "precision_summary": (prec.groupby(["year", "key"])
                              .agg(max_ci_half=("ci_half", "max"),
                                   n_not_distinguishable=("not_distinguishable", "sum"))
                              .reset_index().to_dict("records")),
    }
    (data / "analysis.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

    pd.set_option("display.width", 160)
    print("Ranking sensitivity (mean vs other metrics), lowest Spearman first:")
    print(sens.sort_values("spearman").head(8).to_string(index=False))
    print("\nRanking stability between years:")
    print(stab[["label", "from", "to", "spearman", "max_rise_name", "max_rise", "max_fall_name", "max_fall"]].to_string(index=False))
    print("\nLargest distribution shifts:")
    print(shift.head(10).to_string(index=False))
    print("\nProvincial means not distinguishable from the national mean (count of 34):")
    print(prec[prec.key == "math"].groupby("year").not_distinguishable.sum().to_string())

    if not args.skip_correlations:
        corr = correlations(args.data_dir, C.parse_years(args.years), args.min_pairs)
        if not corr:
            print(f"No raw files in {args.data_dir}: correlations.json not written")
            return 1
        (data / "correlations.json").write_text(json.dumps(corr, ensure_ascii=False), encoding="utf-8")
        print(f"Wrote {data / 'correlations.json'}")
    print("Next: python scripts/05_export_dashboard.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
