# Before and After the New Curriculum

**How did Vietnam's high-school graduation exam scores change when the 2018 curriculum arrived, and did the change look the same in every province?**

An interactive dashboard of national graduation exam (THPT) scores for the 34 provinces of Vietnam, `2024` to `2026`, about 1.1 million candidates a year. 2024 is the last exam under the 2006 curriculum and serves as the "before the reform" baseline; 2025 and 2026 are the first two exams under the 2018 general-education curriculum (GDPT 2018). The 63 pre-merger provinces of 2024 and 2025 are merged into the 34 provinces created in 2025.

**Live dashboard:** <https://mustardlawyer1995.github.io/vietnam-thpt-exam-dashboard/> · **Report:** [Final Report.pdf](Final%20Report.pdf) ([Word](Final%20Report.docx))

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

`verify.py` must report `0 FAIL`. One warning is expected until `data/raw/official_reference.csv` is filled in with figures published by the Ministry of Education and Training.

### Tests

```bash
pytest
```

Part 1 runs steps 03 to 05 and `verify.py` on small synthetic files (no download needed); part 2 checks the committed files in `data/dashboard/`.

### Report (Word and PDF)

`Final Report.docx` is the report to fill in and submit. It follows the course's reference layout (Letter, Times New Roman 11 pt, eight chapters). Build it, and a PDF preview, with:

```bash
python3 scripts/make_pipeline_figure.py     # Figure 5.1 (needs matplotlib)
python3 scripts/make_report_docx.py --pdf   # --pdf needs LibreOffice
```

Fill every dotted blank (`……………`) in Word, then right-click the table of contents, the list of figures and the list of tables and choose *Update Field* > *Update entire table*, and export the PDF from Word (File > Save As > PDF). Rerunning the script overwrites the Word file, so fill it in only after the last rebuild.

`docs/final_report.md` is the earlier Markdown draft (`scripts/make_report_pdf.py` prints it with Edge or Chrome); `python3 scripts/check_submission.py` lists the blanks still empty in it.

## Project layout

```text
index.html          page
Final Report.docx   the report to fill in (built by scripts/make_report_docx.py)
Final Report.pdf    PDF preview of the Word report
front/              dashboard code (see front/README.md)
scripts/            data pipeline, steps 01 to 05, plus verify.py, check_submission.py and make_report_pdf.py
data/dashboard/     JSON and CSV files the dashboard reads
data/raw, clean, processed/   pipeline stages
docs/               source notes, data reports, final report and figures
tests/              pipeline tests
archive/            first single-script version of the pipeline, kept for reference
```

| Step | Reads | Writes |
|---|---|---|
| `01_collect_data.py` | the source repository | `data/raw/*.csv` (git-ignored), `data/raw/collection_metadata.json` |
| `02_inspect_raw.py` | `data/raw/` | `docs/data_inspection_summary.md` |
| `03_clean_merge.py` | `data/raw/` and the province tables in it | `data/processed/summary`, `choices`, `hist/<year>.json`, `meta.json`; `data/clean/cleaning_log.json` |
| `04_process_stats.py` | `data/processed/`, and `data/raw/` for correlations | `data/processed/analysis*.{json,csv}`, `correlations.json` |
| `05_export_dashboard.py` | `data/processed/` | `data/dashboard/` |

Shared paths, subject lists and thresholds live in `scripts/config.py`.

## Data

Exam scores: [sdgedfegw/du-lieu-diem-thi](https://github.com/sdgedfegw/du-lieu-diem-thi) (MIT License), files `du_lieu_diem_thi_2024.csv`, `du-lieu-diem-thi-2025-ct2018.csv` and `du_lieu_diem_thi_2026.csv`. The raw files contain candidate numbers, so they are **not** in this repository; `scripts/01_collect_data.py` downloads them and checks their SHA-256 against the source. Every exported file is aggregated and contains no candidate number, name or date of birth.

Province tables (`data/raw/province_codes_old63.csv`, `province_codes_new34.csv`): built by the team from the code list in the source README and the 2025 provincial merger. Notes on the source, the cleaning rules and the statistics are in `docs/`.

Three analytical ideas (unusual provincial distributions, subject correlations, mean markers) were adapted from public Kaggle notebooks; see Section 3.4 of the report.
