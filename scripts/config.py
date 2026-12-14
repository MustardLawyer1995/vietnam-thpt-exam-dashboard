"""Shared settings for the pipeline: folders, the data source, subjects, thresholds.

Every numbered script (01 to 05) imports this module, so a path or a rule is defined
in one place only.
"""
from __future__ import annotations

import re
from pathlib import Path

# ----------------------------------------------------------------------------
# Folders (all relative to the project root)
# ----------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"              # downloaded files + lookup tables
CLEAN_DIR = ROOT / "data" / "clean"          # cleaning logs
PROCESSED_DIR = ROOT / "data" / "processed"  # aggregates and statistics
DASHBOARD_DIR = ROOT / "data" / "dashboard"  # the files the dashboard reads
DOCS_DIR = ROOT / "docs"

MAPPING_OLD63 = RAW_DIR / "province_codes_old63.csv"   # 63 pre-merger codes -> new code
MAPPING_NEW34 = RAW_DIR / "province_codes_new34.csv"   # the 34 provinces after the 2025 merger
OFFICIAL_REFERENCE = RAW_DIR / "official_reference.csv"

# ----------------------------------------------------------------------------
# Data source: https://github.com/sdgedfegw/du-lieu-diem-thi (MIT License)
# The CSVs are stored with Git LFS; the pointer file holds the SHA-256 of each file.
# ----------------------------------------------------------------------------
SOURCE_REPO = "sdgedfegw/du-lieu-diem-thi"
SOURCE_BRANCH = "main"
SOURCE_LICENSE = "MIT"
SOURCE_FILES = {
    2024: "du_lieu_diem_thi_2024.csv",
    2025: "du-lieu-diem-thi-2025-ct2018.csv",
    2026: "du_lieu_diem_thi_2026.csv",
}
POINTER_URL = "https://raw.githubusercontent.com/{repo}/{branch}/{name}"
MEDIA_URL = "https://media.githubusercontent.com/media/{repo}/{branch}/{name}"

DEFAULT_YEARS = "2024-2026"

# ----------------------------------------------------------------------------
# Exam structure
# ----------------------------------------------------------------------------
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
ELECTIVES = [c for c in RAW_SUBJECT_COLS if c not in ("Toan", "NguVan")]
WANTED_COLS = ["SBD", "Tinh", "MaMonNgoaiNgu", *RAW_SUBJECT_COLS, *BLOCKS]
KEY_LABEL = {key: label for key, label in [*SUBJECTS.values(), *BLOCKS.values()]}
PERSONAL_FIELDS = ["SBD", "HovaTen", "NgaySinh"]  # must never reach an output file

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

# ----------------------------------------------------------------------------
# Statistics (step 04)
# ----------------------------------------------------------------------------
MIN_N_FOR_RANKING = 300   # candidates per province for a subject to be ranked
MIN_PAIRS_FOR_CORR = 500  # candidates with both scores for a correlation

# Files copied to data/dashboard/ by step 05
DASHBOARD_FILES = [
    "summary.json", "choices.json", "meta.json", "analysis.json", "correlations.json",
    "hist/2024.json", "hist/2025.json", "hist/2026.json",
    "summary.csv", "choices.csv",
]


def curriculum(year: int) -> str:
    return "GDPT2018" if year >= NEW_CURRICULUM_FROM else "GDPT2006"


def parse_years(text: str) -> set[int]:
    if "-" in text:
        a, b = text.split("-")
        return set(range(int(a), int(b) + 1))
    return {int(x) for x in text.split(",")}
