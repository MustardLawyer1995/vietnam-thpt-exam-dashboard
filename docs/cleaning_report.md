# Cleaning report

What `scripts/03_clean_merge.py` does to the raw files, and what it found. The full per-year log is `data/clean/cleaning_log.json`; the pre-cleaning profile is `docs/data_inspection_summary.md`.

## Rules

1. **Blank is not zero.** An empty score cell means the candidate did not sit that subject. It stays missing and is left out of every count, mean and share for that subject.
2. **Block scores of 0 are dropped.** In the source, a block score of 0 means a component subject is missing.
3. **Numbers only, in range.** Score cells are converted to numbers; anything not numeric, or outside 0–10 (subjects) or 0–30 (blocks), becomes missing and is counted in the log. A column whose maximum lies between 10 and 1000 would be divided by 100 (older files store 10.00 as 1000); no file in 2024–2026 needed this.
4. **One row per candidate.** A candidate number that appears twice (for example in a main and a second-round file) keeps its first row.
5. **Province.** The `Tinh` column, or the first two digits of the candidate number when `Tinh` is empty. Codes up to 2025 are mapped from 63 to 34 provinces; a code that cannot be mapped becomes "Unknown province" (code -1) and is still counted nationally.
6. **English apart.** English is the foreign-language score of candidates with language code `N1`; "Foreign language (all)" keeps every language.
7. **Never averaged averages.** Every provincial and national figure is recomputed from candidate rows.
8. **Personal fields dropped.** Only the province, the language code and the scores are kept after de-duplication. Candidate numbers, names and dates of birth never reach an output file; `scripts/05_export_dashboard.py`, `scripts/verify.py` and the tests each check this.

## Results

| | 2024 | 2025 | 2026 |
|---|---:|---:|---:|
| Candidates | 1,061,605 | 1,131,136 | 1,208,863 |
| Duplicate candidate numbers removed | 0 | 0 | 0 |
| Province taken from the candidate number | 0 | 0 | 0 |
| Non-numeric or out-of-range score cells | 0 | 0 | 0 |
| Candidates with an unknown province | 0 | 0 | 0 |
| Curriculum | GDPT 2006 | GDPT 2018 | GDPT 2018 |
| Province codes | 63, merged into 34 | 63, merged into 34 | 34 (native) |

The source files were already clean: the rules above changed no value in 2024–2026. They are kept because they make the assumptions explicit and would catch problems in other years.

## Checks after cleaning (`scripts/verify.py`)

`0 FAIL, 0 WARN, 15 PASS`. The checks cover valid ranges, provinces adding up to the national count and mean, the 63 → 34 merge reproducing the 34-province figures, histograms adding up to candidate counts, elective combinations counting each candidate once, and the absence of personal fields. Six further checks compare the national Mathematics candidate counts and means for 2024–2026 with the Ministry's published figures in `data/raw/official_reference.csv`.