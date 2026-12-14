# ARCHIVED: first version of the pipeline, superseded by scripts/03_clean_merge.py.
# Kept for reference only; it is not run and its paths (web/data, mapping/) no longer exist.
"""
build_data.py - Aggregate Vietnam's national high-school graduation exam (THPT) scores
into small JSON/CSV files for the D3 dashboard.

Default scope: 2024-2026 = the last year of the 2006 curriculum (the "before the reform"
baseline) and the first two years of the 2018 general-education curriculum (GDPT 2018).
Change it with --years.

Data source: https://github.com/sdgedfegw/du-lieu-diem-thi (MIT License)
  - Download the per-year CSV files into data/raw/ (see README.md).

Processing rules:
  - Every province-level statistic is recomputed from candidate-level records
    (a naturally weighted mean); we never average averages.
  - An empty cell means the candidate did not sit that subject (NaN), NOT a score of 0.
  - A block (subject-combination) score of 0 means the candidate is missing a component
    subject, so it is dropped (as documented in the source README).
  - Years up to 2025 use the 63 pre-merger province codes, which are merged into the
    34 provinces created by the 2025 administrative merger. 2026 already uses the 34 codes.
  - Candidate numbers (SBD) and any other personal data are NEVER written to the output.

Source column names (Toan, NguVan, SBD, Tinh, ...) are the dataset's own schema; they are
renamed to English keys (math, literature, ...) in every output file.

Usage:
  python build_data.py --data-dir data/raw --out web/data
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # province names on a Windows console

# Years whose "Tinh" column already uses the 34-province codes (per the source README).
NEW_CODE_YEARS = {2026}
# First exam year under the 2018 curriculum (new subject structure and question formats).
NEW_CURRICULUM_FROM = 2025

# source column -> (output key, English label)
SUBJECTS = {
    "Toan": ("math", "Mathematics"),
    "NguVan": ("literature", "Literature"),
    "NgoaiNgu": ("foreign_language", "Foreign language (all)"),
    "TiengAnh": ("english", "English"),  # derived: NgoaiNgu where MaMonNgoaiNgu == N1
    "VatLy": ("physics", "Physics"),
    "HoaHoc": ("chemistry", "Chemistry"),
    "SinhHoc": ("biology", "Biology"),
    "LichSu": ("history", "History"),
    "DiaLy": ("geography", "Geography"),
    "GDCD": ("civics", "Civic education"),
    "KinhTePhapLuat": ("economics_law", "Economics and law"),
    "TinHoc": ("informatics", "Informatics"),
    "CongNgheCongNghiep": ("tech_industrial", "Technology (industrial)"),
    "CongNgheNongNghiep": ("tech_agricultural", "Technology (agricultural)"),
}
# Check the source README for which foreign language blocks A01/D/D07 use.
BLOCKS = {
    "KhoiA": ("A00", "A00 (Math, Physics, Chemistry)"),
    "KhoiA1": ("A01", "A01 (Math, Physics, Foreign language)"),
    "KhoiB": ("B00", "B00 (Math, Chemistry, Biology)"),
    "KhoiC": ("C00", "C00 (Literature, History, Geography)"),
    "KhoiD": ("D", "D (Math, Literature, Foreign language)"),
    "KhoiA02": ("A02", "A02 (Math, Physics, Biology)"),
    "KhoiC01": ("C01", "C01 (Literature, Math, Physics)"),
    "KhoiD07": ("D07", "D07 (Math, Chemistry, Foreign language)"),
}
RAW_SUBJECT_COLS = [c for c in SUBJECTS if c != "TiengAnh"]
WANTED_COLS = ["SBD", "Tinh", "MaMonNgoaiNgu", *RAW_SUBJECT_COLS, *BLOCKS]
KEY_LABEL = {key: label for key, label in [*SUBJECTS.values(), *BLOCKS.values()]}

SUBJECT_THRESHOLDS = {  # output column -> (comparison, threshold)
    "pct_le1": ("le", 1.0),   # failing floor score (<= 1 point)
    "pct_lt5": ("lt", 5.0),   # below 5
    "pct_ge8": ("ge", 8.0),
    "pct_10": ("ge", 10.0),   # perfect score
}
BLOCK_THRESHOLDS = {
    "pct_ge24": ("ge", 24.0),
    "pct_ge27": ("ge", 27.0),
}
EPS = 1e-6
NATIONAL_CODE = "VN"
NATIONAL_NAME = "Vietnam (national)"
UNKNOWN_CODE = -1
UNKNOWN_NAME = "Unknown province"

FILE_RE = re.compile(r"^du[_-]lieu[_-]diem[_-]thi[_-](\d{4})(.*)\.csv$", re.IGNORECASE)


def curriculum(year: int) -> str:
    return "GDPT2018" if year >= NEW_CURRICULUM_FROM else "GDPT2006"


# ----------------------------------------------------------------------------
# File discovery
# ----------------------------------------------------------------------------
def find_files(data_dir: Path, years: set[int], include_round2: bool,
               include_ct2006: bool) -> dict[int, list[Path]]:
    files: dict[int, list[Path]] = {}
    for p in sorted(data_dir.glob("*.csv")):
        m = FILE_RE.match(p.name)
        if not m:
            print(f"  [skip] {p.name}: name does not match du_lieu_diem_thi_<year>...csv")
            continue
        year, suffix = int(m.group(1)), m.group(2).lower().replace("-", "_")
        if year not in years:
            continue  # e.g. the combined 2016-2025 file or 2013-2014
        if "ct2006" in suffix:
            if not include_ct2006:
                print(f"  [skip] {p.name}: independent candidates on the 2006 curriculum "
                      "(use --include-ct2006 to keep them)")
                continue
        elif "dot_2" in suffix:
            if not include_round2:
                print(f"  [skip] {p.name}: second exam round (drop --no-round2 to keep it)")
                continue
        elif suffix not in ("", "_ct2018"):
            print(f"  [skip] {p.name}: unrecognised suffix '{suffix}'")
            continue
        files.setdefault(year, []).append(p)
    return files


# ----------------------------------------------------------------------------
# Reading and cleaning one year
# ----------------------------------------------------------------------------
def read_year(paths: list[Path], log: dict) -> pd.DataFrame:
    frames = []
    for p in paths:
        header = pd.read_csv(p, nrows=0, encoding="utf-8-sig").columns.str.strip()
        cols = [c for c in header if c in WANTED_COLS]
        df = pd.read_csv(p, usecols=lambda c: c.strip() in cols, encoding="utf-8-sig",
                         dtype=str, keep_default_na=True, low_memory=False)
        df.columns = df.columns.str.strip()
        frames.append(df)
        log["files"].append({"file": p.name, "rows": int(len(df))})
    df = pd.concat(frames, ignore_index=True)
    log["rows_raw"] = int(len(df))

    # Drop duplicate candidate numbers (e.g. a candidate in both the main and round-2 file)
    if "SBD" in df.columns:
        sbd = df["SBD"].str.strip()
        dup = sbd.duplicated(keep="first") & sbd.notna()
        log["duplicate_ids_removed"] = int(dup.sum())
        df = df.loc[~dup]
    log["rows"] = int(len(df))

    # Province code: the "Tinh" column; if empty, the first 2 digits of the 8-digit SBD
    province = pd.to_numeric(df["Tinh"].str.strip(), errors="coerce") if "Tinh" in df else \
        pd.Series(np.nan, index=df.index)
    if "SBD" in df.columns:
        from_id = pd.to_numeric(df["SBD"].str.strip().str.zfill(8).str[:2], errors="coerce")
        missing = province.isna()
        log["province_filled_from_id"] = int((missing & from_id.notna()).sum())
        province = province.fillna(from_id)
    out = pd.DataFrame({"province_raw": province.astype("Int64")}, index=df.index)

    # Scores: convert to numbers, check the scale and the valid range
    log["non_numeric_cells"] = {}
    log["rescaled_div100"] = []
    log["out_of_range_cells"] = {}
    for col, top in [(c, 10.0) for c in RAW_SUBJECT_COLS] + [(c, 30.0) for c in BLOCKS]:
        if col not in df.columns:
            continue
        raw = df[col].str.strip().replace("", np.nan)
        val = pd.to_numeric(raw, errors="coerce")
        bad = int((raw.notna() & val.isna()).sum())
        if bad:
            log["non_numeric_cells"][col] = bad
        mx = val.max()
        if pd.notna(mx) and top + EPS < mx <= top * 100 + EPS:
            val = val / 100.0  # stored as 1000 = 10.00, as in the 2013-2014 files
            log["rescaled_div100"].append(col)
        if col in BLOCKS:
            val = val.mask(val <= 0)  # 0 = missing a component subject
        oor = (val < 0) | (val > top + EPS)
        if oor.any():
            log["out_of_range_cells"][col] = int(oor.sum())
            val = val.mask(oor)
        out[col] = val.astype("float32")

    # English on its own (foreign-language code N1)
    if "NgoaiNgu" in out.columns and "MaMonNgoaiNgu" in df.columns:
        is_english = df["MaMonNgoaiNgu"].str.strip().str.upper().eq("N1")
        out["TiengAnh"] = out["NgoaiNgu"].where(is_english)

    # Drop columns that are entirely empty (e.g. civic education from 2025)
    empty = [c for c in out.columns if c != "province_raw" and out[c].notna().sum() == 0]
    return out.drop(columns=empty)


def attach_provinces(df: pd.DataFrame, year: int, old63: pd.DataFrame,
                     new34: pd.DataFrame, log: dict) -> pd.DataFrame:
    new_codes = set(new34["new_code"])
    if year in NEW_CODE_YEARS:
        df["p63"] = pd.array([pd.NA] * len(df), dtype="Int64")
        df["p34"] = df["province_raw"].where(df["province_raw"].isin(new_codes))
    else:
        old_to_new = dict(zip(old63["old_code"], old63["new_code"]))
        df["p63"] = df["province_raw"].where(df["province_raw"].isin(list(old_to_new)))
        df["p34"] = df["p63"].map(old_to_new).astype("Int64")
    unknown = df["p34"].isna()
    log["unmapped_province_rows"] = int(unknown.sum())
    bad_codes = df.loc[unknown, "province_raw"].dropna().astype(int).value_counts().head(10)
    log["unmapped_codes_top"] = {str(k): int(v) for k, v in bad_codes.items()}
    df["p34"] = df["p34"].fillna(UNKNOWN_CODE).astype(int)
    if year not in NEW_CODE_YEARS:
        df["p63"] = df["p63"].fillna(UNKNOWN_CODE).astype(int)
    return df


# ----------------------------------------------------------------------------
# Statistics
# ----------------------------------------------------------------------------
def summarise(values: pd.Series, keys: pd.Series | None, thresholds: dict) -> pd.DataFrame:
    d = pd.DataFrame({"v": values.astype("float64")})
    d["k"] = NATIONAL_CODE if keys is None else keys
    d = d.dropna(subset=["v"])
    if d.empty:
        return pd.DataFrame()
    for name, (op, t) in thresholds.items():
        if op == "le":
            d[name] = d["v"] <= t + EPS
        elif op == "lt":
            d[name] = d["v"] < t - EPS
        else:
            d[name] = d["v"] >= t - EPS
    agg = {"n": ("v", "size"), "mean": ("v", "mean"), "median": ("v", "median"),
           "std": ("v", "std")}
    agg.update({name: (name, "mean") for name in thresholds})
    out = d.groupby("k").agg(**agg).reset_index().rename(columns={"k": "code"})
    for name in thresholds:
        out[name] = out[name] * 100.0
    return out


def value_counts(values: pd.Series, keys: pd.Series | None, width: float | None) -> dict:
    """Count candidates at each score (or per bin when width is given)."""
    v = values.astype("float64")
    v = (np.floor(v / width + EPS) * width) if width else v.round(2)
    d = pd.DataFrame({"v": v.round(2), "k": NATIONAL_CODE if keys is None else keys})
    d = d.dropna(subset=["v"])
    res = {}
    for k, grp in d.groupby("k"):
        vc = grp["v"].value_counts().sort_index()
        res[str(k)] = [[float(s), int(c)] for s, c in vc.items()]
    return res


def build_year(df: pd.DataFrame, year: int, names34: dict, names63: dict) -> tuple[list, dict]:
    levels = [("VN", None, {NATIONAL_CODE: NATIONAL_NAME}), ("P34", "p34", names34)]
    if year not in NEW_CODE_YEARS:
        levels.append(("P63", "p63", names63))

    records = []
    hist = {"year": year, "curriculum": curriculum(year), "subjects": {}, "blocks": {}}
    items = [(c, "subject", *SUBJECTS[c], SUBJECT_THRESHOLDS) for c in SUBJECTS if c in df] + \
            [(c, "block", *BLOCKS[c], BLOCK_THRESHOLDS) for c in BLOCKS if c in df]
    for col, kind, key, label, thr in items:
        for level, key_col, names in levels:
            s = summarise(df[col], None if key_col is None else df[key_col], thr)
            if s.empty:
                continue
            s.insert(0, "year", year)
            s.insert(1, "curriculum", curriculum(year))
            s.insert(2, "level", level)
            s["name"] = s["code"].map(lambda c: names.get(c, UNKNOWN_NAME))
            s["kind"] = kind
            s["key"] = key
            s["label"] = label
            records.append(s)
        # Score distributions: subjects per exact score; blocks in 0.25-point bins (no P63).
        target = hist["subjects"] if kind == "subject" else hist["blocks"]
        width = None if kind == "subject" else 0.25
        target[key] = {NATIONAL_CODE: value_counts(df[col], None, width)[NATIONAL_CODE]}
        hist_levels = [("P34", "p34")]
        if kind == "subject" and year not in NEW_CODE_YEARS:
            hist_levels.append(("P63", "p63"))
        for level, key_col in hist_levels:
            for code, counts in value_counts(df[col], df[key_col], width).items():
                target[key][f"{level}:{code}"] = counts
    return records, hist


ELECTIVES = [c for c in RAW_SUBJECT_COLS if c not in ("Toan", "NguVan")]


def elective_choices(df: pd.DataFrame, year: int, names34: dict) -> pd.DataFrame:
    """Count candidates by their combination of elective subjects.

    2018 curriculum (from 2025): Math and Literature are compulsory, plus 2 electives
    (the foreign language is one of the electives). A combination is the list of elective
    subjects with a score, e.g. "physics+chemistry". n_electives other than 2 usually
    means the candidate was absent from part of the exam.
    """
    cols = [c for c in ELECTIVES if c in df]
    taken = df[cols].notna()
    combo = pd.Series("", index=df.index)
    for c in cols:
        combo = combo.mask(taken[c], combo + "+" + SUBJECTS[c][0])
    d = pd.DataFrame({"combo": combo.str.lstrip("+").replace("", "(none)"),
                      "n_electives": taken.sum(axis=1).astype(int), "p34": df["p34"]})
    out = []
    for level, key_col in [("VN", None), ("P34", "p34")]:
        by = ["combo", "n_electives"] + ([key_col] if key_col else [])
        g = d.groupby(by).size().rename("n").reset_index()
        g["code"] = g[key_col] if key_col else NATIONAL_CODE
        g["pct"] = g["n"] / g.groupby("code")["n"].transform("sum") * 100.0
        g["name"] = g["code"].map(
            lambda c: NATIONAL_NAME if c == NATIONAL_CODE else names34.get(c, UNKNOWN_NAME))
        g["level"] = level
        out.append(g)
    res = pd.concat(out, ignore_index=True)
    res["label"] = res["combo"].map(lambda k: " + ".join(KEY_LABEL.get(x, x) for x in k.split("+")))
    res.insert(0, "year", year)
    res = res.sort_values(["level", "code", "n"], ascending=[False, True, False],
                          key=lambda s: s.astype(str) if s.name == "code" else s)
    return res[["year", "level", "code", "name", "combo", "label", "n_electives", "n", "pct"]]


# ----------------------------------------------------------------------------
# Output
# ----------------------------------------------------------------------------
def to_json_records(df: pd.DataFrame) -> list[dict]:
    df = df.copy()
    for c in df.select_dtypes(include="float").columns:
        df[c] = df[c].round(3)
    df = df.astype(object).where(pd.notna(df), None)
    return df.to_dict(orient="records")


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))


def parse_years(text: str) -> set[int]:
    if "-" in text:
        a, b = text.split("-")
        return set(range(int(a), int(b) + 1))
    return {int(x) for x in text.split(",")}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data-dir", type=Path, default=HERE / "data" / "raw")
    ap.add_argument("--out", type=Path, default=HERE / "web" / "data")
    ap.add_argument("--mapping-dir", type=Path, default=HERE / "mapping")
    ap.add_argument("--years", default="2024-2026", help="e.g. 2024-2026 or 2024,2026")
    ap.add_argument("--no-round2", action="store_true",
                    help="skip the second-round exam files (2020, 2021)")
    ap.add_argument("--include-ct2006", action="store_true",
                    help="also include 2025 independent candidates on the 2006 curriculum")
    args = ap.parse_args(argv)

    old63 = pd.read_csv(args.mapping_dir / "province_codes_old63.csv")
    new34 = pd.read_csv(args.mapping_dir / "province_codes_new34.csv")
    missing_new = set(old63["new_code"]) - set(new34["new_code"])
    if missing_new or new34["new_code"].nunique() != 34 or old63["old_code"].nunique() != 64:
        print(f"ERROR in the mapping tables: new codes missing from the 34-province table: {missing_new}")
        return 1
    names34 = dict(zip(new34["new_code"], new34["new_name"]))
    names63 = dict(zip(old63["old_code"], old63["old_name"]))

    files = find_files(args.data_dir, parse_years(args.years), not args.no_round2,
                       args.include_ct2006)
    if not files:
        print(f"No CSV files found in {args.data_dir}")
        return 1

    all_records, all_choices, meta_years = [], [], {}
    for year in sorted(files):
        print(f"== {year}: {', '.join(p.name for p in files[year])}")
        log = {"files": []}
        df = read_year(files[year], log)
        df = attach_provinces(df, year, old63, new34, log)
        records, hist = build_year(df, year, names34, names63)
        all_records.extend(records)
        if year >= NEW_CURRICULUM_FROM:
            all_choices.append(elective_choices(df, year, names34))
        write_json(args.out / "hist" / f"{year}.json", hist)
        log["curriculum"] = curriculum(year)
        log["province_scheme"] = ("34 provinces (native codes)" if year in NEW_CODE_YEARS
                                  else "63 pre-merger provinces, merged into 34")
        log["subjects"] = [SUBJECTS[c][0] for c in SUBJECTS if c in df]
        log["blocks"] = [BLOCKS[c][0] for c in BLOCKS if c in df]
        meta_years[str(year)] = log
        print(f"   {log['rows']:,} candidates | duplicate IDs removed: "
              f"{log.get('duplicate_ids_removed', 0):,} | unknown province: "
              f"{log['unmapped_province_rows']:,} | subjects: {len(log['subjects'])}")
        if log["rescaled_div100"]:
            print(f"   ! divided by 100: {log['rescaled_div100']}")
        if log["out_of_range_cells"] or log["non_numeric_cells"]:
            print(f"   ! bad cells: out of range {log['out_of_range_cells']}, "
                  f"non-numeric {log['non_numeric_cells']}")
        del df

    summary = pd.concat(all_records, ignore_index=True)
    cols = ["year", "curriculum", "level", "code", "name", "kind", "key", "label", "n", "mean",
            "median", "std", *SUBJECT_THRESHOLDS, *BLOCK_THRESHOLDS]
    summary = summary.reindex(columns=cols)
    args.out.mkdir(parents=True, exist_ok=True)
    summary.to_csv(args.out / "summary.csv", index=False, encoding="utf-8-sig", float_format="%.4f")
    write_json(args.out / "summary.json", to_json_records(summary))
    if all_choices:
        choices = pd.concat(all_choices, ignore_index=True)
        choices.to_csv(args.out / "choices.csv", index=False, encoding="utf-8-sig",
                       float_format="%.4f")
        write_json(args.out / "choices.json", to_json_records(choices))
        print(f"Wrote {len(choices):,} elective-combination rows (choices.json)")
    write_json(args.out / "meta.json", {
        "source": "https://github.com/sdgedfegw/du-lieu-diem-thi (MIT License)",
        "notes": [
            "An empty cell means the candidate did not sit that subject; it is not counted as 0.",
            "pct_* columns are percentages of the candidates who sat that subject or block.",
            "From 2025 the exam follows the 2018 curriculum (GDPT2018): subjects and question "
            "formats changed, so 2024 is not directly comparable with 2025-2026.",
            "Up to 2025, the 63 pre-merger province codes are merged into the 34 provinces with "
            "the mapping table; 2026 uses the 34-province codes natively.",
            "Block score distributions use 0.25-point bins (value = lower bound of the bin).",
            f"code = {UNKNOWN_CODE} marks candidates whose province could not be identified.",
        ],
        "subjects": {key: label for key, label in SUBJECTS.values()},
        "blocks": {key: label for key, label in BLOCKS.values()},
        "source_columns": {src: key for src, (key, _) in [*SUBJECTS.items(), *BLOCKS.items()]},
        "provinces34": {int(k): v for k, v in names34.items()},
        "provinces63": {int(k): v for k, v in names63.items()},
        "old_to_new": {int(a): int(b) for a, b in zip(old63["old_code"], old63["new_code"])},
        "years": meta_years,
    })
    print(f"\nDone. Wrote {len(summary):,} summary rows to {args.out}")
    print("Next: python verify.py --out", args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
