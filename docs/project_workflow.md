## Project Workflow

We organised the project into six phases. Each phase ended with a concrete deliverable and an exit check, and the next phase started only once that check passed. Phases 3 and 4 overlapped, because the shared state built in Phase 3 let each view be developed independently.

| Phase | Main activities | Deliverable | Exit check |
|---|---|---|---|
| 1. Research questions and design | Defined the research questions, each answerable by one view; sketched three alternative layouts and chose one | Final research questions; layout sketches with the reasons for the chosen design | Every research question maps to at least one view |
| 2. Data pipeline and verification | Downloaded the 2024–2026 candidate-level files; wrote the numbered pipeline in `scripts/` (download, inspection, cleaning and merging the 63 pre-merger provinces into 34, statistics, export) and `scripts/verify.py` (independent checks) | Aggregated JSON files for the dashboard; cleaning log in `data/clean/cleaning_log.json` | `verify.py` reports 0 FAIL; no personal data in the output |
| 3. Core views and shared state | Built the page skeleton with one shared state (year, subject, province, score range) synchronised with the URL; built the province map and the score-distribution histogram | Two linked views running on GitHub Pages | Brushing the histogram updates the map, and the URL restores the same view |
| 4. Analytical views | Built the elective-combination chart, the province ranking view and the province detail view; ran the supporting analysis (rank sensitivity to mean, median and share ≥ 8) | All views implemented | Every figure shown on screen is read from the JSON files, not typed by hand |
| 5. Narrative, polish and evaluation | Wrote the guided introduction (martini-glass structure); showed the data rules in the interface; checked colour-blind safety and mobile layout; evaluated the dashboard | Near-final dashboard; evaluation results | Issues found during evaluation are fixed or listed under Limitations |
| 6. Documentation and submission | Wrote the report, slides and demo video; ran the pre-submission checklist | Report (PDF), slides, video, GitHub repository and live demo link | Checklist complete (below) |

### Quality gates

- **Data:** `verify.py` must report 0 FAIL before any figure goes into the dashboard or the report. It checks value ranges, that provincial figures add up to the national ones, that the 63 → 34 province merge reproduces the 34-province figures, that score distributions and elective combinations add up to the candidate counts, and that no candidate numbers, names or dates of birth appear in the output.
- **Figures in the text:** every number quoted in the report is traced back to `summary.csv` or `choices.csv`, and a second team member checks it.
- **Comparisons across curricula:** 2024 (2006 curriculum) and 2025–2026 (2018 curriculum) differ in subjects and question formats, so we describe changes as shifts in the score distribution, not as changes in student ability.

### Pre-submission checklist

- GitHub repository and live demo links on the first page of the report; the repository README explains how to run the project
- Data source and its licence (MIT) cited; raw candidate-level data is not in the repository
- `verify.py`: 0 FAIL
- Every finding has a figure, a screenshot and a statement of how certain it is
- Limitations cover the curriculum change, the province merger, the crawled nature of the data and candidates with other than two electives
- No placeholders or leftover drafting notes; one consistent voice throughout
- AI-use disclosure included
- Report, slides and video submitted; every member also submits on Blackboard
