# Data inspection summary

Written by `scripts/02_inspect_raw.py` from the raw files in `data/raw/`, before any cleaning. Counts only: no personal value is shown.

## du_lieu_diem_thi_2024.csv

- Rows: 1,061,605; columns: 27
- Duplicate candidate numbers: 0
- Distinct province codes: 63
- Personal columns present (dropped in step 03, never exported): SBD

| subject          |     sat |   blank_pct |   non_numeric |   out_of_range |   min |   max |   grid_step |
|:-----------------|--------:|------------:|--------------:|---------------:|------:|------:|------------:|
| math             | 1045613 |        1.50 |             0 |              0 |  0.00 |  9.80 |        0.20 |
| literature       | 1050101 |        1.10 |             0 |              0 |  0.00 | 10.00 |        0.01 |
| foreign_language |  912705 |       14.00 |             0 |              0 |  0.00 | 10.00 |        0.20 |
| physics          |  345615 |       67.40 |             0 |              0 |  0.00 | 10.00 |        0.25 |
| chemistry        |  346518 |       67.40 |             0 |              0 |  0.00 | 10.00 |        0.25 |
| biology          |  342378 |       67.70 |             0 |              0 |  0.00 | 10.00 |        0.25 |
| history          |  706214 |       33.50 |             0 |              0 |  0.00 | 10.00 |        0.25 |
| geography        |  704682 |       33.60 |             0 |              0 |  0.00 | 10.00 |        0.25 |
| civics           |  583609 |       45.00 |             0 |              0 |  0.00 | 10.00 |        0.25 |

## du-lieu-diem-thi-2025-ct2018.csv

- Rows: 1,131,136; columns: 26
- Duplicate candidate numbers: 0
- Distinct province codes: 63
- Personal columns present (dropped in step 03, never exported): SBD

| subject           |     sat |   blank_pct |   non_numeric |   out_of_range |   min |   max |   grid_step |
|:------------------|--------:|------------:|--------------:|---------------:|------:|------:|------------:|
| math              | 1126172 |        0.40 |             0 |              0 |  0.00 | 10.00 |        0.05 |
| literature        | 1126726 |        0.40 |             0 |              0 |  0.00 |  9.75 |        0.01 |
| foreign_language  |  357723 |       68.40 |             0 |              0 |  0.00 | 10.00 |        0.25 |
| physics           |  347599 |       69.30 |             0 |              0 |  0.00 | 10.00 |        0.05 |
| chemistry         |  240135 |       78.80 |             0 |              0 |  0.75 | 10.00 |        0.05 |
| biology           |   69895 |       93.80 |             0 |              0 |  0.85 | 10.00 |        0.05 |
| history           |  481293 |       57.50 |             0 |              0 |  0.00 | 10.00 |        0.05 |
| geography         |  476472 |       57.90 |             0 |              0 |  0.00 | 10.00 |        0.05 |
| economics_law     |  246401 |       78.20 |             0 |              0 |  1.25 | 10.00 |        0.05 |
| informatics       |    7602 |       99.30 |             0 |              0 |  1.35 | 10.00 |        0.05 |
| tech_industrial   |    2290 |       99.80 |             0 |              0 |  2.30 | 10.00 |        0.05 |
| tech_agricultural |   22048 |       98.10 |             0 |              0 |  1.55 | 10.00 |        0.05 |

## du_lieu_diem_thi_2026.csv

- Rows: 1,208,863; columns: 26
- Duplicate candidate numbers: 0
- Distinct province codes: 34
- Personal columns present (dropped in step 03, never exported): SBD

| subject           |     sat |   blank_pct |   non_numeric |   out_of_range |   min |   max |   grid_step |
|:------------------|--------:|------------:|--------------:|---------------:|------:|------:|------------:|
| math              | 1192437 |        1.40 |             0 |              0 |  0.45 | 10.00 |        0.05 |
| literature        | 1197227 |        1.00 |             0 |              0 |  0.00 |  9.75 |        0.01 |
| foreign_language  |  344227 |       71.50 |             0 |              0 |  0.50 | 10.00 |        0.06 |
| physics           |  385930 |       68.10 |             0 |              0 |  0.00 | 10.00 |        0.05 |
| chemistry         |  250803 |       79.30 |             0 |              0 |  0.45 | 10.00 |        0.05 |
| biology           |   68923 |       94.30 |             0 |              0 |  1.20 | 10.00 |        0.05 |
| history           |  565056 |       53.30 |             0 |              0 |  0.00 | 10.00 |        0.05 |
| geography         |  443885 |       63.30 |             0 |              0 |  0.00 | 10.00 |        0.05 |
| economics_law     |  282519 |       76.60 |             0 |              0 |  0.75 | 10.00 |        0.05 |
| informatics       |   18264 |       98.50 |             0 |              0 |  1.60 | 10.00 |        0.05 |
| tech_industrial   |    7209 |       99.40 |             0 |              0 |  2.35 | 10.00 |        0.05 |
| tech_agricultural |   31079 |       97.40 |             0 |              0 |  1.20 | 10.00 |        0.05 |

## What step 03 does with this

- A blank cell means the candidate did not sit the subject: it stays missing and is never counted as 0.
- Non-numeric and out-of-range cells are set to missing and counted in `data/clean/cleaning_log.json`.
- Duplicate candidate numbers keep their first row.
- Province codes up to 2025 are the 63 pre-merger codes and are mapped to the 34 new provinces.
- `grid_step` is the smallest gap between two scores that occur. It differs by subject and year, so the dashboard histogram groups scores into bands of 0.5 or 1 point instead of plotting every possible score.
