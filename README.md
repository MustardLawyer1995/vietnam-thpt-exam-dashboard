# Vietnam THPT Exam Score Dashboard, 2024–2026

**How did Vietnam's high-school graduation exam scores change when the 2018 curriculum arrived, and did the change look the same in every province?**

An interactive dashboard of national graduation exam (THPT) scores for the 34 provinces of Vietnam, `2024` to `2026`, about 1.1 million candidates a year. 2024 is the last exam under the 2006 curriculum and serves as the "before the reform" baseline; 2025 and 2026 are the first two exams under the 2018 general-education curriculum (GDPT 2018). The 63 pre-merger provinces of 2024 and 2025 are merged into the 34 provinces created in 2025.

**Live dashboard:** <https://mustardlawyer1995.github.io/vietnam-thpt-exam-dashboard/> · **Report:** [Final Report.docx](Final%20Report.docx)

## How to run

You need Python 3. The dashboard has no dependencies and no build step, and its data is already in `data/dashboard/`.

```bash
git clone https://github.com/MustardLawyer1995/vietnam-thpt-exam-dashboard.git
cd vietnam-thpt-exam-dashboard
python3 -m http.server 8000 --bind 127.0.0.1
```

Open <http://127.0.0.1:8000/>. Use a local server: opening `index.html` as a `file://` page does not work because the browser blocks the data requests. In VS Code, the **Run THPT dashboard (Local Web)** launch configuration starts the server and the browser for you.

### Rebuild the data (optional)

Step 01 downloads about 250 MB from GitHub, so it needs internet. Run from the project root:

```bash
pip install -r requirements.txt
python3 scripts/01_collect_data.py
python3 scripts/02_inspect_raw.py
python3 scripts/03_clean_merge.py
python3 scripts/04_process_stats.py
python3 scripts/05_export_dashboard.py
python3 scripts/verify.py
```

`verify.py` must report `0 FAIL`. It also compares the national Mathematics candidate counts and means for 2024–2026 with the Ministry of Education and Training's published figures in `data/raw/official_reference.csv` (currently `0 FAIL, 0 WARN, 15 PASS`).

### Tests

```bash
pytest
```

Part 1 runs steps 03 to 05 and `verify.py` on small synthetic files (no download needed); part 2 checks the committed files in `data/dashboard/`.

## Project layout

```text
index.html          page
Final Report.docx   the report
docs/               data_pipeline.drawio, source of Figure 5.1 (open in draw.io); language_breakdown.png
front/              dashboard code (see front/README.md)
scripts/            data pipeline, steps 01 to 05, plus verify.py
data/dashboard/     JSON and CSV files the dashboard reads
data/raw, clean, processed/   pipeline stages
tests/              pipeline tests
archive/            first single-script version of the pipeline, kept for reference
```

| Step | Reads | Writes |
|---|---|---|
| `01_collect_data.py` | the source repository | `data/raw/*.csv` (git-ignored), `data/raw/collection_metadata.json` |
| `02_inspect_raw.py` | `data/raw/` | `docs/data_inspection_summary.md` (local only; summarised in Table 2.4 of the report) |
| `03_clean_merge.py` | `data/raw/` and the province tables in it | `data/processed/summary`, `choices`, `hist/<year>.json`, `meta.json`; `data/clean/cleaning_log.json` |
| `04_process_stats.py` | `data/processed/`, and `data/raw/` for correlations | `data/processed/analysis*.{json,csv}`, `correlations.json` |
| `05_export_dashboard.py` | `data/processed/` | `data/dashboard/` |

Shared paths, subject lists and thresholds live in `scripts/config.py`.

### Languages

The code is split almost evenly between the Python pipeline and the JavaScript dashboard. The table counts non-blank lines (comments included) in the files under version control; the data files and the old code in `archive/` are left out.

| Language | Used for | Files | Lines | Share |
|---|---|---:|---:|---:|
| JavaScript | dashboard views, shared state, URL sync (`front/js/`) | 19 | 1,227 | 43.6% |
| Python | data pipeline, `verify.py` and tests (`scripts/`, `tests/`) | 8 | 1,202 | 42.8% |
| CSS | page layout and chart styles (`front/css/`) | 5 | 191 | 6.8% |
| HTML | page structure (`index.html`) | 1 | 157 | 5.6% |
| YAML | GitHub Pages workflow (`.github/workflows/`) | 1 | 34 | 1.2% |
| **Total** | | **34** | **2,811** | **100%** |

![Source code by language](docs/language_breakdown.png)

## Data

Exam scores: [sdgedfegw/du-lieu-diem-thi](https://github.com/sdgedfegw/du-lieu-diem-thi) (MIT License), files `du_lieu_diem_thi_2024.csv`, `du-lieu-diem-thi-2025-ct2018.csv` and `du_lieu_diem_thi_2026.csv`. The raw files contain candidate numbers, so they are **not** in this repository; `scripts/01_collect_data.py` downloads them and checks their SHA-256 against the source. Every exported file is aggregated and contains no candidate number, name or date of birth.

Province tables (`data/raw/province_codes_old63.csv`, `province_codes_new34.csv`): built by the author from the code list in the source README and the 2025 provincial merger. The source, the cleaning rules and the statistics are described in Chapter 2 of the report.

Three analytical ideas (unusual provincial distributions, subject correlations, mean markers) were adapted from public Kaggle notebooks; see Section 4.2 of the report.
