"""Automated sanity and contract tests for the THPT exam-score data pipeline.

Part 1 runs steps 03 to 05 and verify.py end to end on small synthetic raw files that copy
the column layout of the real source files, so it runs in seconds without downloading
anything. Part 2 checks the files committed in data/dashboard/ that the live dashboard reads.

Run from the project root:  pytest
"""
from __future__ import annotations

import importlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import config as C  # noqa: E402
import verify  # noqa: E402

clean_merge = importlib.import_module("03_clean_merge")
process_stats = importlib.import_module("04_process_stats")
export_dashboard = importlib.import_module("05_export_dashboard")

DASH = ROOT / "data" / "dashboard"

OLD_CODES = list(range(1, 65))
NEW_CODES = [1, 4, 8, 11, 12, 14, 15, 19, 20, 22, 24, 25, 31, 33, 37, 38, 40, 42, 44, 46, 48,
             51, 52, 56, 66, 68, 75, 79, 80, 82, 86, 91, 92, 96]
OLD_COLS = ["Toan", "NguVan", "VatLy", "HoaHoc", "SinhHoc", "LichSu", "DiaLy", "GDCD", "NgoaiNgu"]
NEW_COLS = ["Toan", "NguVan", "VatLy", "HoaHoc", "SinhHoc", "LichSu", "DiaLy", "KinhTePhapLuat",
            "TinHoc", "CongNgheCongNghiep", "CongNgheNongNghiep", "NgoaiNgu"]
N = 4000
RAW_DIR = [None]  # set by the fixture
PROCESSED = [None]


def make_year(rng, year, codes, cols, new_curriculum):
    tinh = rng.choice(codes, N)
    df = pd.DataFrame({"SBD": [f"{t:02d}{i:06d}" for i, t in enumerate(tinh)], "Nam": year, "Tinh": tinh})
    electives = [c for c in cols if c not in ("Toan", "NguVan")]
    if new_curriculum:  # each candidate sits exactly two electives
        picks = np.array([rng.choice(len(electives), 2, replace=False) for _ in range(N)])
    for j, c in enumerate(cols):
        step = 0.2 if c == "Toan" else 0.25
        v = np.clip(np.round(rng.normal(6, 1.8, N) / step) * step, 0, 10)
        if c in ("Toan", "NguVan"):
            v[rng.random(N) < 0.01] = np.nan
        elif new_curriculum:
            k = electives.index(c)
            v[~((picks[:, 0] == k) | (picks[:, 1] == k))] = np.nan
        else:
            v[rng.random(N) < 0.4] = np.nan
        df[c] = v.round(2)
    df["MaMonNgoaiNgu"] = np.where(rng.random(N) < 0.95, "N1", "N3")
    df["KhoiA"] = (df.Toan + df.VatLy + df.HoaHoc).fillna(0).round(2)
    df["KhoiD"] = (df.Toan + df.NguVan + df.NgoaiNgu).fillna(0).round(2)
    return df


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    """Synthetic raw files -> step 03 -> step 04 -> step 05; returns the dashboard folder."""
    raw = tmp_path_factory.mktemp("raw")
    processed = tmp_path_factory.mktemp("processed")
    clean = tmp_path_factory.mktemp("clean")
    out = tmp_path_factory.mktemp("dashboard")
    rng = np.random.default_rng(0)
    make_year(rng, 2024, OLD_CODES, OLD_COLS, False).to_csv(raw / "du_lieu_diem_thi_2024.csv", index=False)
    make_year(rng, 2025, OLD_CODES, NEW_COLS, True).to_csv(raw / "du-lieu-diem-thi-2025-ct2018.csv", index=False)
    make_year(rng, 2026, NEW_CODES, NEW_COLS, True).to_csv(raw / "du_lieu_diem_thi_2026.csv", index=False)
    RAW_DIR[0], PROCESSED[0] = raw, processed
    assert clean_merge.main(["--data-dir", str(raw), "--out", str(processed), "--clean-dir", str(clean)]) == 0
    assert (clean / "cleaning_log.json").exists()
    assert process_stats.main(["--data", str(processed), "--data-dir", str(raw),
                               "--min-n", "20", "--min-pairs", "50"]) == 0
    assert export_dashboard.main(["--src", str(processed), "--out", str(out)]) == 0
    return out


def test_outputs_exist(built):
    for name in C.DASHBOARD_FILES:
        assert (built / name).exists(), name


def test_verify_passes(built, tmp_path):
    empty_ref = tmp_path / "ref.csv"
    empty_ref.write_text("year,key,metric,value,tolerance,source\n", encoding="utf-8")
    assert verify.main(["--out", str(built), "--reference", str(empty_ref)]) == 0


def test_verify_catches_tampering(built, tmp_path):
    bad = tmp_path / "bad"
    bad.mkdir()
    for f in built.rglob("*"):
        if f.is_file():
            target = bad / f.relative_to(built)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(f.read_bytes())
    s = pd.read_csv(bad / "summary.csv")
    s.loc[s.index[s.level == "P34"][0], "n"] += 5
    s.to_csv(bad / "summary.csv", index=False)
    ref = tmp_path / "ref.csv"
    ref.write_text("year,key,metric,value,tolerance,source\n", encoding="utf-8")
    assert verify.main(["--out", str(bad), "--reference", str(ref)]) == 1


def test_no_personal_data(built):
    for f in built.rglob("*"):
        if f.is_file():
            text = f.read_text(encoding="utf-8")
            assert "SBD" not in text and "HovaTen" not in text and "NgaySinh" not in text, f.name


def test_blank_is_not_zero(built):
    s = pd.read_csv(built / "summary.csv")
    math = s[(s.level == "VN") & (s.key == "math") & (s.year == 2026)].iloc[0]
    assert math.n < N  # about 1% of the synthetic candidates have no Mathematics score
    assert math.pct_le1 < 1  # blanks were not counted as zeros


def test_national_equals_weighted_provinces(built):
    s = pd.read_csv(built / "summary.csv")
    for (year, key), g in s[s.kind == "subject"].groupby(["year", "key"]):
        vn = g[g.level == "VN"].iloc[0]
        p34 = g[g.level == "P34"]
        assert p34.n.sum() == vn.n
        assert abs((p34["mean"] * p34.n).sum() / p34.n.sum() - vn["mean"]) < 1e-3


def test_elective_shares_sum_to_100(built):
    c = pd.read_csv(built / "choices.csv")
    vn = c[(c.level == "VN") & (c.n_electives == 2)]
    for year, g in vn.groupby("year"):
        assert g.pct.sum() == pytest.approx(100, abs=0.05)


def test_analysis_runs(built):
    a = json.loads((built / "analysis.json").read_text(encoding="utf-8"))
    assert {"ranking_sensitivity", "ranking_stability", "distribution_shift"} <= set(a)
    assert a["ranking_stability"] and a["ranking_sensitivity"]
    for r in a["ranking_sensitivity"] + a["ranking_stability"]:
        assert -1 <= r["spearman"] <= 1
    for name in ("ranking_sensitivity", "ranking_stability", "distribution_shift", "precision"):
        assert (PROCESSED[0] / f"analysis_{name}.csv").exists()


def test_correlations(built):
    c = json.loads((built / "correlations.json").read_text(encoding="utf-8"))
    assert set(c) == {"2024", "2025", "2026"}
    for year in c.values():
        k = len(year["keys"])
        assert len(year["r"]) == k and len(year["n"]) == k
        for i in range(k):
            for j in range(k):
                assert year["n"][i][j] == year["n"][j][i]
                if year["r"][i][j] is not None:
                    assert -1 <= year["r"][i][j] <= 1
        text = json.dumps(year)
        assert "SBD" not in text


# ----------------------------------------------------------------------------
# Part 2: the committed dashboard files
# ----------------------------------------------------------------------------
def test_dashboard_files_exist_and_nonempty():
    for name in C.DASHBOARD_FILES:
        p = DASH / name
        assert p.exists(), f"Missing dashboard export: {name}"
        assert p.stat().st_size > 0, f"Empty dashboard export: {name}"


def test_dashboard_summary_schema_and_provinces():
    s = pd.read_csv(DASH / "summary.csv", encoding="utf-8-sig")
    assert {"year", "curriculum", "level", "code", "name", "kind", "key", "n", "mean",
            "median", "std", "pct_lt5", "pct_ge8"} <= set(s.columns)
    assert set(s.year) == {2024, 2025, 2026}
    assert set(s[s.year == 2024].curriculum) == {"GDPT2006"}
    assert set(s[s.year >= 2025].curriculum) == {"GDPT2018"}
    p34 = s[(s.level == "P34") & (s.code.astype(str) != str(C.UNKNOWN_CODE))]
    assert p34.code.nunique() == 34
    subj = s[s.kind == "subject"]
    assert subj["mean"].between(0, 10).all()


def test_dashboard_has_no_personal_data():
    for f in DASH.rglob("*"):
        if f.is_file():
            text = f.read_text(encoding="utf-8-sig")
            for field in C.PERSONAL_FIELDS:
                assert f'"{field}"' not in text and not text.startswith(f"{field},"), (f.name, field)


def test_dashboard_math_national_candidates_plausible():
    s = pd.read_csv(DASH / "summary.csv", encoding="utf-8-sig")
    vn = s[(s.level == "VN") & (s.key == "math")].set_index("year")
    assert vn.n.between(800_000, 1_300_000).all()
