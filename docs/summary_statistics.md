# Summary statistics

National figures from `data/processed/summary.csv` (written by `scripts/03_clean_merge.py`). `n` is the number of candidates who sat the subject. 2024 follows the 2006 curriculum and 2025–2026 the 2018 curriculum, so changes between 2024 and 2025 mix a different exam with a different group of candidates: read them as "the distribution shifted", not "students got better or worse".

## Mean score (0–10)

| Subject | 2024 | 2025 | 2026 |
|---|---:|---:|---:|
| Mathematics | 6.45 | 4.78 | 5.65 |
| Literature | 7.23 | 7.00 | 6.50 |
| Foreign language (all) | 5.52 | 5.41 | 5.09 |
| English | 5.51 | 5.38 | 5.07 |
| Physics | 6.67 | 6.99 | 5.56 |
| Chemistry | 6.68 | 6.06 | 6.28 |
| Biology | 6.28 | 5.78 | 5.84 |
| History | 6.57 | 6.52 | 6.19 |
| Geography | 7.19 | 6.63 | 5.10 |
| Civic education | 8.16 | – | – |
| Economics and law | – | 7.69 | 5.02 |
| Informatics | – | 6.78 | 6.07 |
| Technology (industrial) | – | 5.79 | 6.50 |
| Technology (agricultural) | – | 7.72 | 6.96 |

## Candidates who sat the subject

| Subject | 2024 | 2025 | 2026 |
|---|---:|---:|---:|
| Mathematics | 1,045,613 | 1,126,172 | 1,192,437 |
| Literature | 1,050,101 | 1,126,726 | 1,197,227 |
| Foreign language (all) | 912,705 | 357,723 | 344,227 |
| Physics | 345,615 | 347,599 | 385,930 |
| Chemistry | 346,518 | 240,135 | 250,803 |
| Biology | 342,378 | 69,895 | 68,923 |
| History | 706,214 | 481,293 | 565,056 |
| Geography | 704,682 | 476,472 | 443,885 |
| Economics and law | – | 246,401 | 282,519 |
| Informatics | – | 7,602 | 18,264 |

From 2025 the foreign language is an elective and every candidate chooses two electives, which is why Foreign language and Biology fall so sharply.

## Share below 5 and at 8 or more (%)

| Subject | < 5: 2024 | 2025 | 2026 | ≥ 8: 2024 | 2025 | 2026 |
|---|---:|---:|---:|---:|---:|---:|
| Mathematics | 17.5 | 56.4 | 38.0 | 19.0 | 5.5 | 15.6 |
| Literature | 5.1 | 6.2 | 11.1 | 36.0 | 26.7 | 13.6 |
| English | 42.7 | 38.2 | 50.3 | 14.5 | 5.4 | 7.1 |
| Physics | 16.3 | 9.8 | 39.4 | 27.2 | 30.8 | 10.8 |
| Geography | 4.4 | 18.7 | 47.0 | 31.0 | 26.7 | 4.1 |
| Economics and law | – | 2.6 | 47.9 | – | 49.1 | 1.3 |

## Largest shifts in the national distribution

Wasserstein-1 distance in score points (how far the whole distribution moved), from `data/processed/analysis_distribution_shift.csv`:

| Subject | Years | Mean | Distance |
|---|---|---|---:|
| Economics and law | 2025 → 2026 | 7.69 → 5.02 | 2.67 |
| Mathematics | 2024 → 2025 | 6.45 → 4.78 | 1.67 |
| Geography | 2025 → 2026 | 6.63 → 5.10 | 1.53 |
| Physics | 2025 → 2026 | 6.99 → 5.56 | 1.43 |
| Chemistry | 2024 → 2025 | 6.68 → 6.07 | 0.62 |