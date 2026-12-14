# Correlation notes

`scripts/04_process_stats.py` (part B) computes, for each year, Pearson's correlation between every pair of subjects over the candidates who sat **both**, and the number of such candidates. Pairs with fewer than 500 candidates are left empty. The result, `data/dashboard/correlations.json`, holds one coefficient and one count per pair and year, so it contains no candidate-level data. The idea of a subject-correlation heatmap was adapted from public Kaggle notebooks on Vietnamese exam scores (see the report, Section 3.4).

## Selected pairs

| Pair | 2024 | 2025 | 2026 |
|---|---:|---:|---:|
| Mathematics – Physics | 0.56 | 0.71 | 0.73 |
| Mathematics – Chemistry | 0.46 | 0.73 | 0.71 |
| Mathematics – Biology | 0.30 | 0.74 | 0.76 |
| Physics – Chemistry | 0.39 | 0.75 | 0.74 |
| Chemistry – Biology | 0.41 | 0.74 | 0.74 |
| History – Geography | 0.66 | 0.76 | 0.71 |
| Literature – History | 0.47 | 0.53 | 0.53 |
| Mathematics – Literature | 0.42 | 0.38 | 0.47 |
| Mathematics – Foreign language | 0.57 | 0.48 | 0.48 |
| Literature – Foreign language | 0.34 | 0.19 | 0.21 |

Every coefficient in this table rests on at least 44,964 candidates (Chemistry – Biology, 2025), so sampling error is negligible; the differences between years are real differences in the data.

## How to read them

- **Science pairs jumped from 2024 to 2025** (for example Mathematics – Biology from 0.30 to 0.74). In 2024 nearly every natural-science candidate sat Physics, Chemistry and Biology together; from 2025 candidates choose two electives, so the people who sit Biology are a different, self-selected group. A change in correlation can come from who sits the subject, not only from the exam.
- **Correlation is not causation** and says nothing about individual candidates.
- **Restricted range lowers r.** A subject that only strong candidates choose has a narrower spread, which tends to make its correlations smaller.
- In the dashboard, grey cells mark pairs with too few candidates, and clicking a cell switches the other views to that subject.