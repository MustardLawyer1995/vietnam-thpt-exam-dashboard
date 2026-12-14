"""End-to-end tests of build_data.py, verify.py and analysis.py on small synthetic data.

The synthetic files copy the column layout of the real source files, so the tests run in
seconds without downloading anything.  Run with:  python -m pytest -q
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import analysis  # noqa: E402
import correlations  # noqa: E402
import build_data  # noqa: E402
import verify  # noqa: E402

OLD_CODES = list(range(1, 65))
NEW_CODES = [1, 4, 8, 11, 12, 14, 15, 19, 20, 22, 24, 25, 31, 33, 37, 38, 40, 42, 44, 46, 48,
             51, 52, 56, 66, 68, 75, 79, 80, 82, 86, 91, 92, 96]
OLD_COLS = ["Toan", "NguVan", "VatLy", "HoaHoc", "SinhHoc", "LichSu", "DiaLy", "GDCD", "NgoaiNgu"]
NEW_COLS = ["Toan", "NguVan", "VatLy", "HoaHoc", "SinhHoc", "LichSu", "DiaLy", "KinhTePhapLuat",
            "TinHoc", "CongNgheCongNghiep", "CongNgheNongNghiep", "NgoaiNgu"]
N = 4000
RAW_DIR = [None]  # set by the fixture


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
    raw = tmp_path_factory.mktemp("raw")
    out = tmp_path_factory.mktemp("out")
    rng = np.random.default_rng(0)
    make_year(rng, 2024, OLD_CODES, OLD_COLS, False).to_csv(raw / "du_lieu_diem_thi_2024.csv", index=False)
    make_year(rng, 2025, OLD_CODES, NEW_COLS, True).to_csv(raw / "du-lieu-diem-thi-2025-ct2018.csv", index=False)
    make_year(rng, 2026, NEW_CODES, NEW_COLS, True).to_csv(raw / "du_lieu_diem_thi_2026.csv", index=False)
    RAW_DIR[0] = raw
    code = build_data.main(["--data-dir", str(raw), "--out", str(out)])
    assert code == 0
    return out


def test_outputs_exist(built):
    for name in ("summary.json", "summary.csv", "choices.json", "meta.json",
                 "hist/2024.json", "hist/2025.json", "hist/2026.json"):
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
    assert analysis.main.__code__.co_argcount == 0
    sys_argv = sys.argv
    try:
        sys.argv = ["analysis.py", "--data", str(built), "--min-n", "20"]
        assert analysis.main() == 0
    finally:
        sys.argv = sys_argv
    a = json.loads((built / "analysis.json").read_text(encoding="utf-8"))
    assert {"ranking_sensitivity", "ranking_stability", "distribution_shift"} <= set(a)
    assert a["ranking_stability"] and a["ranking_sensitivity"]
    for r in a["ranking_sensitivity"] + a["ranking_stability"]:
        assert -1 <= r["spearman"] <= 1


def test_correlations(built):
    assert correlations.main(["--data-dir", str(RAW_DIR[0]), "--out", str(built), "--min-pairs", "50"]) == 0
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