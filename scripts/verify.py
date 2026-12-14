"""
verify.py - Independent checks on the files exported to data/dashboard/ by steps 03 to 05.

Checks:
  1. Means and medians are in the valid range (subjects 0-10, blocks 0-30).
  2. Candidates across the 34 provinces (including "Unknown province") add up to the
     national count, and their weighted mean equals the national mean.
  3. Merging the 63 pre-merger provinces with the mapping table reproduces the
     34-province figures (years up to 2025).
  4. Score distributions (hist/<year>.json) add up to the candidate counts in the summary.
  5. Elective combinations count every candidate exactly once.
  6. The output contains no personal fields (candidate number, name, date of birth).
  7. (Optional) Agreement with official Ministry of Education and Training figures
     entered in data/raw/official_reference.csv.
  8. Warnings (not failures): yearly candidate totals outside 0.8-1.3 million;
     a noticeable share of candidates with an unknown province.

Usage:  python scripts/verify.py [--out data/dashboard]
Exits with code 1 if any check FAILS.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import pandas as pd

import config as C

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
TOL_MEAN = 1e-3

results: list[tuple[str, str, str]] = []

# Colours for [PASS], [WARN] and [FAIL] in a terminal; plain text when the output is redirected
# to a file or NO_COLOR is set.
COLOURS = {"PASS": "\033[32m", "WARN": "\033[33m", "FAIL": "\033[31m"}
RESET = "\033[0m"


def use_colour() -> bool:
    if os.environ.get("NO_COLOR") or not sys.stdout.isatty():
        return False
    if os.name == "nt":
        os.system("")  # switches on colour codes in the Windows console
    return True


def paint(text: str, status: str, on: bool) -> str:
    return f"{COLOURS[status]}{text}{RESET}" if on else text


def check(name: str, ok: bool, detail: str = "") -> None:
    results.append(("PASS" if ok else "FAIL", name, detail))


def warn(name: str, detail: str) -> None:
    results.append(("WARN", name, detail))


def weighted(df: pd.DataFrame, by: list[str]) -> pd.DataFrame:
    d = df.assign(_s=df["mean"] * df["n"])
    g = d.groupby(by, as_index=False).agg(n=("n", "sum"), _s=("_s", "sum"))
    g["mean"] = g["_s"] / g["n"]
    return g.drop(columns="_s")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=C.DASHBOARD_DIR)
    ap.add_argument("--reference", type=Path, default=C.OFFICIAL_REFERENCE)
    args = ap.parse_args(argv)

    s = pd.read_csv(args.out / "summary.csv", encoding="utf-8-sig")
    meta = json.loads((args.out / "meta.json").read_text(encoding="utf-8"))
    key = ["year", "kind", "key"]

    # 1. Value ranges
    for kind, top in [("subject", 10), ("block", 30)]:
        part = s[s["kind"] == kind]
        bad = part[(part["mean"] < 0) | (part["mean"] > top) |
                   (part["median"] < 0) | (part["median"] > top)]
        check(f"{kind.capitalize()} means/medians within [0, {top}]", bad.empty, f"{len(bad)} bad rows")
    pct_cols = [c for c in s.columns if c.startswith("pct_")]
    bad = ((s[pct_cols] < 0) | (s[pct_cols] > 100)).any(axis=1).sum()
    check("pct_* columns within [0, 100]", bad == 0, f"{bad} bad rows")

    # 2. 34 provinces add up to the national figures
    vn = s[s["level"] == "VN"].set_index(key)
    p34 = weighted(s[s["level"] == "P34"], key).set_index(key)
    joined = vn[["n", "mean"]].join(p34.add_suffix("_p34"), how="outer")
    n_bad = joined[joined["n"] != joined["n_p34"]]
    m_bad = joined[(joined["mean"] - joined["mean_p34"]).abs() > TOL_MEAN]
    check("34-province candidate counts = national", n_bad.empty,
          "" if n_bad.empty else n_bad.head().to_string())
    check("34-province weighted mean = national mean", m_bad.empty,
          "" if m_bad.empty else m_bad.head().to_string())

    # 3. 63 pre-merger provinces -> 34 provinces
    old_to_new = {int(k): int(v) for k, v in meta["old_to_new"].items()}
    p63 = s[s["level"] == "P63"].copy()
    if p63.empty:
        warn("63 -> 34 province merge", "no 63-province rows in the output")
    else:
        p63["code"] = p63["code"].astype(int).map(lambda c: old_to_new.get(c, -1))
        g = weighted(p63, key + ["code"]).set_index(key + ["code"])
        ref = s[(s["level"] == "P34") & s["year"].isin(p63["year"].unique())].copy()
        ref["code"] = ref["code"].astype(int)
        ref = ref.set_index(key + ["code"])[["n", "mean"]]
        j = ref.join(g.add_suffix("_63"), how="outer")
        bad = j[(j["n"] != j["n_63"]) | ((j["mean"] - j["mean_63"]).abs() > TOL_MEAN)]
        check("Merged 63 provinces match the 34-province figures", bad.empty,
              "" if bad.empty else bad.head().to_string())

    # 4. Score distributions match the candidate counts
    hist_bad = []
    for year in sorted(s["year"].unique()):
        path = args.out / "hist" / f"{year}.json"
        if not path.exists():
            hist_bad.append(f"missing {path.name}")
            continue
        h = json.loads(path.read_text(encoding="utf-8"))
        for kind, group in [("subject", h["subjects"]), ("block", h["blocks"])]:
            for col, scopes in group.items():
                total = sum(c for _, c in scopes["VN"])
                n = vn.loc[(year, kind, col), "n"]
                if total != n:
                    hist_bad.append(f"{year} {col}: distribution {total} != {n}")
    check("Score distributions add up to candidate counts", not hist_bad, "; ".join(hist_bad[:5]))

    # 5. Elective combinations count every candidate once
    choices_path = args.out / "choices.csv"
    if choices_path.exists():
        ch = pd.read_csv(choices_path, encoding="utf-8-sig")
        bad = []
        for year, part in ch.groupby("year"):
            rows = meta["years"][str(year)]["rows"]
            n_vn = part.loc[part["level"] == "VN", "n"].sum()
            n_34 = part.loc[part["level"] == "P34", "n"].sum()
            if not n_vn == n_34 == rows:
                bad.append(f"{year}: national {n_vn}, 34 provinces {n_34}, candidates {rows}")
            pct = part.groupby(["level", "code"])["pct"].sum()
            if ((pct - 100).abs() > 0.01).any():
                bad.append(f"{year}: percentages do not sum to 100")
        check("Elective combinations add up to candidate counts", not bad, "; ".join(bad))

    # 6. No personal data in the output
    leaked = []
    for p in args.out.rglob("*"):
        if p.is_file() and p.suffix in (".json", ".csv"):
            text = p.read_text(encoding="utf-8-sig")
            for word in ("SBD", "HovaTen", "NgaySinh"):
                if f'"{word}"' in text or f",{word}," in text or text.startswith(word):
                    leaked.append(f"{p.name}:{word}")
    check("No candidate number/name/date of birth in output", not leaked, ", ".join(leaked))

    # 7. Official figures (entered by the team from the Ministry's published score distributions)
    if args.reference.exists():
        ref = pd.read_csv(args.reference, encoding="utf-8-sig", comment="#").dropna(how="all")
        if ref.empty:
            warn("Official figures", f"{args.reference.name} has no rows yet")
        for _, r in ref.iterrows():
            year, subject, metric, value = int(r["year"]), r["key"], r["metric"], float(r["value"])
            default_tol = 0.01 if metric != "n" else 0
            tol = float(r["tolerance"]) if pd.notna(r.get("tolerance")) else default_tol
            try:
                ours = float(vn.loc[(year, "subject", subject), metric])
            except KeyError:
                check(f"Official {year} {subject} {metric}", False, "not found in summary")
                continue
            check(f"Official {year} {subject} {metric}", abs(ours - value) <= tol,
                  f"ours {ours:.3f} / official {value:.3f} (source: {r.get('source', '')})")
    else:
        warn("Official figures", f"{args.reference.name} not found, comparison skipped")

    # 8. Warnings
    for year, log in meta["years"].items():
        if not 800_000 <= log["rows"] <= 1_300_000:
            warn(f"Candidates in {year}", f"{log['rows']:,} (outside 0.8-1.3 million; check the file)")
        share = log["unmapped_province_rows"] / max(log["rows"], 1)
        if share > 0.001:
            warn(f"Unknown province in {year}",
                 f"{share:.2%} of candidates; unknown codes: {log['unmapped_codes_top']}")

    colour = use_colour()
    width = max(len(n) for _, n, _ in results)
    for status, name, detail in results:
        print(f"{paint(f'[{status}]', status, colour)} {name.ljust(width)}  {detail}".rstrip())
    n_fail = sum(1 for r in results if r[0] == "FAIL")
    n_warn = sum(1 for r in results if r[0] == "WARN")
    n_pass = sum(1 for r in results if r[0] == "PASS")
    summary = f"{n_fail} FAIL, {n_warn} WARN, {n_pass} PASS"
    print("\n" + paint(summary, "FAIL" if n_fail else "WARN" if n_warn else "PASS", colour))
    return 1 if n_fail else 0


if __name__ == "__main__":
    sys.exit(main())
