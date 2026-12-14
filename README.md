# Before and After the New Curriculum: Vietnam's High-School Graduation Exam, 2024–2026

**Live dashboard:** <https://mustardlawyer1995.github.io/vietnam-thpt-exam-dashboard/> · **Report:** [report/report.md](report/report.md)

A Python pipeline that turns candidate-level exam records (about 1 million rows per year) into small, verified JSON files, a robustness analysis, and an interactive D3 dashboard with six linked views. Three analytical ideas (unusual provincial distributions, subject correlations, mean markers) were adapted from public Kaggle notebooks; see Section 3.4 of the report.

**Scope:** 2024 is the last exam under the 2006 curriculum and serves as the "before the reform" baseline. 2025 and 2026 are the first two exams under the 2018 general-education curriculum (GDPT 2018). Use `--years` to change the scope, e.g. `--years 2017-2026`.

## Layout

```
thpt-project/
├── build_data.py              # reads the yearly CSVs -> web/data/*.json
├── verify.py                  # independent checks on the output
├── analysis.py                # ranking sensitivity and stability, distribution shift, confidence intervals
├── correlations.py            # correlation between subjects per year (aggregated; needs the raw files)
├── check_submission.py        # fails while the report still has unfinished parts
├── tests/test_pipeline.py     # pytest: whole pipeline on synthetic data
├── report/                    # report, user-test protocol, figures
├── .github/workflows/pages.yml  # deploys web/ to GitHub Pages
├── official_reference.csv     # official Ministry figures, entered by the team, for cross-checking
├── requirements.txt
├── mapping/
│   ├── province_codes_old63.csv   # 63 pre-merger province codes (+ former Hà Tây) -> new province code
│   └── province_codes_new34.csv   # the 34 provinces after the 2025 merger
├── data/raw/                  # downloaded CSVs go here — NOT committed (see .gitignore)
└── web/                       # the dashboard (index.html, css/, js/) and its data (data/)
```

## How to run

1. Install the dependencies: `pip install -r requirements.txt` (Python 3.10 or later).
2. Download **3 files** from <https://github.com/sdgedfegw/du-lieu-diem-thi> (MIT License) into `data/raw/`. The 3.87 GB combined Kaggle bundle is not needed.
   - `du_lieu_diem_thi_2024.csv`
   - `du-lieu-diem-thi-2025-ct2018.csv` (a `ct2006` file, if present, is skipped automatically)
   - `du_lieu_diem_thi_2026.csv`

   The files are stored with Git LFS; download them through the GitHub web page or `https://media.githubusercontent.com/media/sdgedfegw/du-lieu-diem-thi/main/<file name>`. Either `-` or `_` in file names works. Files for other years and the combined file are ignored.

   Do not use the 2026 data from the TruongThuHa / duongtrongnguyen123 repositories: they carry no license, the author asks that the data not be republished, and the format differs (English cannot be separated from other foreign languages). Their published total of 1,200,202 candidates is only useful as a cross-check.
3. `python build_data.py` (options: `--years 2025-2026`, `--include-ct2006`).
4. `python verify.py` — it must report `0 FAIL`. One warning is expected until `official_reference.csv` is filled in.
5. `python analysis.py` — writes `web/data/analysis.json` and `analysis_*.csv` (used by the ranking view and the report).
6. `python correlations.py` — writes `web/data/correlations.json` for the subject-correlation heatmap.
7. `python -m pytest -q` — runs the 9 pipeline tests on synthetic data (no download needed).
8. Before submitting: `python check_submission.py` lists anything in the report still marked `TO FILL`.

## Dashboard (`web/`)

**Live dashboard:** <https://mustardlawyer1995.github.io/vietnam-thpt-exam-dashboard/>

A static D3 v7 page (`web/index.html`, `web/css/`, `web/js/`) that reads only the JSON files in `web/data/`.

- **Run locally:** `python -m http.server 8000 --directory web`, then open <http://localhost:8000>. Opening `index.html` directly from disk does not work, because browsers block `fetch` on `file://` URLs.
- **Deploy:** publish the `web/` folder with GitHub Pages (for example with a workflow that uploads `web/` as the Pages artifact, or by copying it into `docs/` and choosing "Deploy from a branch → /docs").
- **Views:** key findings (computed from the data at load time), a tile-grid map of the 34 provinces, score distributions by year, elective combinations, a province ranking, a province profile and a subject-correlation heatmap. All views share one state (year, subject, measure, province, score range, elective combination), which is mirrored in the URL so any view can be shared as a link. Every chart has a table view.
- **Code layout:** `state.js` (shared state and URL), `data.js` (loading and lookups), `measures.js` (what the map and ranking show; colour scales), `ui.js` (tooltip, tables, legends), one module per view, and `main.js` (filters and wiring).

## Output (`web/data/`)

**`summary.json` / `summary.csv`** — tidy data, one row per (year × level × province × subject or block):

| column | meaning |
|---|---|
| `year`, `curriculum` | exam year; `GDPT2006` (2024) or `GDPT2018` (2025–2026) |
| `level`, `code`, `name` | `VN` national / `P34` 34 provinces / `P63` 63 pre-merger provinces (2024–2025 only); `code = -1` is an unknown province |
| `kind`, `key`, `label` | `subject` or `block`; English key (`math`, `physics`, `A00`, …); English label |
| `n`, `mean`, `median`, `std` | candidates who sat that subject or block, and their statistics |
| `pct_le1`, `pct_lt5`, `pct_ge8`, `pct_10` | % of candidates at or below the failing floor (≤ 1), below 5, at or above 8, and with a perfect 10 (subjects) |
| `pct_ge24`, `pct_ge27` | % scoring at least 24 and at least 27 (blocks) |

**`hist/<year>.json`** — score distributions: `subjects[key]["VN" | "P34:<code>" | "P63:<code>"] = [[score, candidates], …]`. Block distributions use 0.25-point bins.

**`choices.json` / `choices.csv`** (2025–2026 only) — candidates by **elective combination**, nationally and for the 34 provinces. Candidates sit Mathematics, Literature and 2 electives (the foreign language is an elective), so a combination is the list of electives with a score.

| column | meaning |
|---|---|
| `combo`, `label` | e.g. `physics+chemistry` / "Physics + Chemistry" |
| `n_electives` | number of electives with a score; anything other than 2 usually means a partial absence — filter on `n_electives == 2` for charts |
| `n`, `pct` | candidates and their share of the national or provincial total |

2024 has no such table because candidates then took the combined natural-science or social-science papers; compare subject participation through `n` in `summary.json` instead.

**`meta.json`** — subject and block labels, the source-column-to-key mapping, province names, the 63 → 34 merge table, and a processing log per year (rows, duplicate IDs removed, unknown province codes, rescaled columns). The log belongs in the Data Processing section of the report.

## Processing rules (state these in the report)

- An empty cell means the candidate did not sit that subject; it is not a score of 0. A block score of 0 means a component subject is missing, so it is dropped.
- Every provincial figure is recomputed from candidate-level records; averages are never averaged. `verify.py` checks this.
- The province code comes from the `Tinh` column, or from the first two digits of the candidate number when `Tinh` is empty.
- A candidate number that appears in both a main and a second-round file is counted once.
- English is reported separately (`english`, language code `N1`) from foreign languages overall.
- The output never contains candidate numbers, names or dates of birth.

## Results of the first run on the real data (2026-12-14)

- Candidates: 1,061,605 (2024), 1,131,136 (2025), 1,208,863 (2026). The 2026 count is 0.7% above the 1,200,202 published by the TruongThuHa crawl.
- No candidate has an unknown province code.
- For every one of the 34 provinces, the ratio of 2026 candidates (native codes) to 2025 candidates (merged from old codes) lies between 1.01 and 1.10, close to the national ratio of 1.06. A wrongly assigned code would stand out, so the mapping is very likely correct.
- 99.1% (2025) and 98.5% (2026) of candidates have exactly two electives.

## Still to check by hand

1. **Province names.** The 63 old codes follow the Ministry's list of provincial departments of education. The names of the 34 new codes were inferred from the code list in the source README (they match the administrative code of each merged province's name-giving member). Compare both files in `mapping/` with the province table in the source README.
2. **Block labels** (`A01`, `D`, `D07`): check in the source README which foreign language these blocks use, and edit `BLOCKS` in `build_data.py` if needed.
3. **2024 vs 2025–2026 are different curricula.** From 2025 the subjects, the question formats (true/false, short answer) and subject choice all changed. Say that "the score distribution shifted", not that "students got better or worse". 2024 has civic education and the combined science papers; 2025 onwards adds informatics, technology, and economics and law.
4. **2025:** the source splits the 2006-curriculum (independent candidates) and 2018-curriculum files; only the 2018 file is used.
5. Fill in `official_reference.csv` with a few figures from the Ministry's published score distributions (e.g. the national mean in Mathematics each year) and rerun `verify.py`.
