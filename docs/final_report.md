# Before and After the New Curriculum: Vietnam's High-School Graduation Exam, 2024–2026

**Course:** IT138IU Data Science and Data Visualization, International University – VNU-HCM
**Group:** ……………
**Lecturer:** ……………
**Submitted:** ……………

<!-- Fill in every dotted blank below, then run: python scripts/make_report_pdf.py
     python scripts/check_submission.py lists any blank still left. -->

| Member | Student ID | Email |
|---|---|---|
| …………… | …………… | …………… |
| …………… | …………… | …………… |
| …………… | …………… | …………… |
| …………… | …………… | …………… |

**Live dashboard:** https://mustardlawyer1995.github.io/vietnam-thpt-exam-dashboard/
**Source code:** https://github.com/MustardLawyer1995/vietnam-thpt-exam-dashboard

---

## Abstract

In 2025 Vietnam's national high-school graduation exam (*kỳ thi tốt nghiệp THPT*) moved from the 2006 to the 2018 general-education curriculum. Students now sit Mathematics, Literature and two electives of their choice instead of fixed subject blocks. In the same year the country merged its 63 provinces into 34. We built a reproducible pipeline that turns about 3.4 million candidate-level records from 2024, 2025 and 2026 into verified aggregates, and an interactive D3 dashboard with six linked views to explore three questions: how score distributions changed, which electives students chose, and how provinces compare. The national Mathematics mean fell from 6.45 to 4.78 in the first new-curriculum exam, and the share of Mathematics scores below 5 rose from 17.5% to 56.4%. Biology lost 80% of its candidates once it became optional, and History + Geography became the most common pair of electives (26.3% in 2025, 22.9% in 2026). Provincial differences in Mathematics stayed large (about 2 points between the highest and the lowest province) and their order barely moved (Spearman ρ = 0.98 between 2025 and 2026). For elective subjects, by contrast, provincial rankings changed sharply across the curriculum change (Biology ρ = −0.21), a selection effect that makes naive year-to-year comparisons of electives misleading.

## 1. Introduction

### 1.1 Motivation

The graduation exam is the largest standardised assessment in Vietnam: more than a million candidates a year, and its scores also decide university admission. 2025 brought two changes at once:

1. **A new curriculum.** Under the 2018 curriculum, candidates take two compulsory subjects (Mathematics, Literature) and choose two electives from up to nine subjects, including the new Economics and law, Informatics and two Technology subjects. Question formats changed too.
2. **A new map.** The 63 provinces were merged into 34 on 1 July 2025.

Public discussion of the results tends to rely on a few headline numbers (the national mean, the count of perfect scores). We wanted a tool that lets a reader see whole distributions, compare provinces on a consistent 34-province map across all three years, and understand what students chose when they were first allowed to choose.

### 1.2 Research questions

| # | Question | Main view |
|---|---|---|
| RQ1 | How did the score distribution of each subject change from the last old-curriculum exam (2024) to the first two new-curriculum exams (2025, 2026)? | Score distribution |
| RQ2 | Which pairs of electives did candidates choose, and how did those choices differ between provinces? | Elective combinations + map |
| RQ3 | How large are the differences between provinces, and are provincial rankings stable across measures and years? | Map + province ranking + province profile |

### 1.3 Target users and tasks

- **Students, parents and teachers** who want to put a score in context ("how many candidates scored 8 or more in Physics in my province?").
- **Journalists and education researchers** who need to compare provinces and years quickly and share a specific view (every view is a URL).

Typical tasks: look up a value; compare two provinces; compare years; find extremes; filter by score range or elective combination.

## 2. Data

### 2.1 Source and licence

Candidate-level scores come from the GitHub repository [sdgedfegw/du-lieu-diem-thi](https://github.com/sdgedfegw/du-lieu-diem-thi) (MIT License), which compiles the public score look-up pages published each year. We use three files:

| Year | File | Curriculum | Candidates after cleaning |
|---|---|---|---|
| 2024 | `du_lieu_diem_thi_2024.csv` | 2006 | 1,061,605 |
| 2025 | `du-lieu-diem-thi-2025-ct2018.csv` | 2018 | 1,131,136 |
| 2026 | `du_lieu_diem_thi_2026.csv` | 2018 | 1,208,863 |

Each file was checked against the SHA-256 hash published by the repository (Git LFS pointer). In 2025 a small number of candidates repeated the exam under the old curriculum; they are in a separate file (`ct2006`) and are excluded by default (`--include-ct2006` adds them).

**Privacy.** The raw files contain candidate numbers (SBD) and, in some years, names and dates of birth. The raw files never leave the local machine (`data/raw/` is git-ignored); the dashboard and the repository contain only aggregates, and a test fails if any of these fields appears in the output.

### 2.2 Processing rules

`scripts/03_clean_merge.py` applies the following rules, and records counts for each in `data/clean/cleaning_log.json` (summarised in `docs/cleaning_report.md`; the raw files were first profiled by `scripts/02_inspect_raw.py`, see `docs/data_inspection_summary.md`):

| Rule | Why |
|---|---|
| A blank score means *did not sit the subject* and is never counted as 0 | Otherwise every elective would look disastrous: most candidates do not sit most electives |
| Scores outside 0–10 are rejected; scores stored ×100 are rescaled | Defensive; no such cells were found in 2024–2026 |
| Duplicate candidate numbers are dropped (first occurrence kept) | 0 duplicates were found |
| A missing province code is filled from the first two digits of the candidate number | The candidate number starts with the exam council code |
| Old province codes (63) are mapped to the 34 new provinces with `data/raw/province_codes_old63.csv` | Makes 2024 and 2025 comparable with 2026, which uses the new codes |
| National and provincial means are weighted by candidate counts; we never average averages | Averaging provincial means would give Lai Châu the same weight as Hà Nội |
| The English score is derived from the foreign-language score where the language code is N1 | Lets us separate English from other foreign languages |
| Two-elective combinations are counted only for candidates who sat exactly two electives (99.1% in 2025, 98.5% in 2026) | Candidates exempt from or sitting extra subjects would distort the shares |

Outputs: `summary.csv/json` (one row per year × level × place × subject or block, with n, mean, median, sd and threshold shares), `hist/<year>.json` (exact score distributions), `choices.csv/json` (elective combinations) and `meta.json` (processing log).

### 2.3 Verification

`scripts/verify.py` re-checks the exported files independently of the code that produced them. On the real data it reports **0 FAIL, 9 PASS, 1 WARN**:

- every value is within its valid range;
- for every year and subject, the 34 provincial counts add up to the national count, and the count-weighted provincial means equal the national mean;
- re-merging the 63 old provinces reproduces the 34-province figures;
- every score distribution adds up to its candidate count, and elective shares add up to 100%;
- no candidate numbers, names or dates of birth appear in the output;
- the one warning: `data/raw/official_reference.csv` has no official figures yet. Once it has rows, `verify.py` compares each with our output.

**Comparison with official figures.** The Ministry of Education and Training publishes score distributions for each subject every year. The table compares them with our figures for Mathematics.

<!-- Copy each official value from the Ministry's published score distribution, add the same rows to
     data/raw/official_reference.csv (year,key,metric,value,tolerance,source), rerun scripts/verify.py
     and write its result in the line under the table. Leave a row out rather than estimate it. -->

| Year | Figure | Official (Ministry) | Ours | Difference | Source |
|---|---|---:|---:|---:|---|
| 2024 | Candidates who sat Mathematics | …………… | 1,045,613 | …………… | …………… |
| 2024 | National mean, Mathematics | …………… | 6.45 | …………… | …………… |
| 2025 | Candidates who sat Mathematics | …………… | 1,126,172 | …………… | …………… |
| 2025 | National mean, Mathematics | …………… | 4.78 | …………… | …………… |
| 2026 | Candidates who sat Mathematics | …………… | 1,192,437 | …………… | …………… |
| 2026 | National mean, Mathematics | …………… | 5.65 | …………… | …………… |

Result of `verify.py` with these figures: …………… FAIL, …………… PASS, …………… WARN.

As a plausibility check of the province mapping, the ratio of 2026 to 2025 candidates lies between 1.01 and 1.10 for all 34 provinces (national: 1.06); a wrong mapping would produce outliers. Our 2026 total (1,208,863) is within 0.7% of an independent count from another crawl (1,200,202).

Thirteen automated tests (`tests/test_pipeline.py`, run with `pytest`) run steps 03 to 05 on synthetic data with the same column layout and check the committed dashboard files. They check, among other things, that blanks are not counted as zeros, that tampering with one provincial count makes `verify.py` fail, and that no personal fields leak into the output.

## 3. Design

### 3.1 Overview: guided start, then free exploration

![Figure 1. The top of the dashboard: key findings, filters and the first row of views.](figures/fig1_overview.png)

*Figure 1. The dashboard opens with four key findings above a single row of filters.*

The page follows a *martini-glass* structure. It opens with four key findings, each computed from the data at load time (no number is typed by hand). Selecting a finding sets up the views below to show it; from there the reader explores freely. A single row of filters (year, subject, map measure) sits above all views and stays visible while scrolling. Active selections appear as removable chips, and *Reset all* returns to the default view.

All views read from one shared state (year, subject, measure, province, score range, elective combination). The state is mirrored in the URL, so any view can be bookmarked or shared, and every view re-renders when the state changes.

### 3.2 Views and encodings

| View | Data | Marks and channels | Interaction |
|---|---|---|---|
| **Province map** (tile grid) | One value per province: mean, median, difference from the national mean, share ≥ 8, share < 5, candidates, distance of the province's whole distribution from the national one; or the share in a brushed score range or choosing an elective pair | Equal squares placed roughly by geography; value → colour (sequential single-hue blue; diverging red–grey–blue for differences) | Hover highlights the province in every view; click selects it |
| **Score distribution** | Share of candidates in each score band, per year | Grouped columns, one colour per year; a dashed line at each year's mean (value in the legend) | Brush a score range → the map and ranking show the share of candidates in that range |
| **Elective combinations** | Share choosing each pair, 2025 and 2026 (top 10) | Horizontal grouped bars | Click a pair → the map and ranking show where it was chosen |
| **Province ranking** | Same values as the map, sorted | Horizontal bars; national reference line; labels only for the top, bottom and selected province | Hover and click as on the map; tooltip shows rank and 95% confidence interval |
| **Province profile** | Selected province vs national mean for every subject | Dumbbell plot with the difference labelled | Updates with the selected province and year |
| **How subjects go together** | Pearson correlation between every pair of subjects, among candidates who sat both | Lower-triangle heatmap, diverging red–grey–blue scale centred on 0 | Follows the selected year; selecting a cell switches the dashboard to that subject |

Every chart has a *Table* button that shows the same numbers as a table, for screen-reader users and for anyone who wants exact values.

### 3.3 Alternatives we considered

| Decision | Alternatives | Choice and reason |
|---|---|---|
| Map | (a) geographic choropleth of the 34 provinces; (b) tile grid; (c) no map, ranking only | **(b).** A choropleth makes large, thinly populated mountain provinces dominate visually, and reliable boundary files for the new 34 provinces were not available. The tile grid gives every province the same visual weight while keeping a rough north-to-south layout. The ranking (c) is kept as a second view for exact comparison. |
| Score distribution | (a) one line per year over every exact score; (b) cumulative distribution; (c) grouped columns over score bands | **(c).** Our first version used (a) and produced a comb-like zigzag: each year uses a different score grid (steps of 0.2 for 2024 Mathematics, 0.25 for many subjects, 0.05 under the new curriculum, and nearly arbitrary values in Literature), so exact-score percentages reflect the grid, not the students. (b) is grid-free but hard for a general audience to read. Bands of 0.5 points contain the same number of attainable scores for every grid except 0.2; subjects that use the 0.2 grid in any year get 1-point bands. |
| Elective choices | (a) Sankey diagram from subjects to pairs; (b) 9 × 9 matrix; (c) ranked bars of pairs | **(c).** With about 36 possible pairs, a Sankey or matrix is mostly empty or unreadable; the ten most common pairs cover the large majority of candidates, and bars make 2025 vs 2026 easy to compare. |
| Year comparison | (a) small multiples per year; (b) colour per year in the same chart | **(b)** for the distribution and choices, because the comparison between years is the point; the map shows one year at a time to keep the colour scale meaningful. |

### 3.4 Ideas adapted from Kaggle notebooks

Before finalising the design we reviewed public Kaggle notebooks that analyse Vietnamese exam scores. They are static Python notebooks (seaborn/matplotlib), but three of their analytical ideas fitted our questions, and we adapted them as interactive features:

| Idea in the notebook | Notebook | How we adapted it |
|---|---|---|
| Spotting a province whose score distribution looks abnormal (a spike near 9 in Hà Giang's 2018 Mathematics scores, later linked to score tampering) | Do Vuong, P., *[Visualization] Vietnam National High School* [9] | A map measure, *Unusual distribution*, that scores every province by the Wasserstein-1 distance between its distribution and the national one, so outliers can be found for any subject and year instead of by inspecting histograms one by one (F8) |
| Scatter plots of Mathematics against Physics and against English; a correlation heatmap of all subjects | Do Vuong [9]; Prata, M., *Vietnam College Entrance Scores* [10] | The *How subjects go together* heatmap, computed from candidate-level data but published only as aggregates (one coefficient and count per pair and year), linked to the subject filter (F7) |
| A dashed line at the mean on each score distribution | Prata [10] | One dashed line per year in the year's colour; the mean is written in the legend so that labels never collide |

We did not reuse code from these notebooks: they work on other years and on raw candidate rows, while our views read only aggregated JSON.

### 3.5 Colour

- **Years** use three hues (teal 2024, orange 2025, blue 2026), checked with a palette validator for separation under common colour-vision deficiencies. Two of them are lighter than ideal against white, so every use is paired with a legend label, and every chart has a table view.
- **Magnitude** (map, ranking) uses a single-hue light-to-dark blue scale; **differences from the national mean** use a diverging red–grey–blue scale with neutral grey at zero. We avoided rainbow scales.
- Text never takes a series colour; values and labels stay in the text colour.

## 4. Implementation

- **Pipeline:** Python 3 with pandas, in five numbered steps under `scripts/` that share one `config.py`: `01_collect_data.py` (download with SHA-256 check), `02_inspect_raw.py` (profile of the raw files), `03_clean_merge.py` (cleaning, 63 → 34 provinces, aggregation), `04_process_stats.py` (robustness statistics and subject correlations) and `05_export_dashboard.py` (copies the compact files to `data/dashboard/`), followed by `verify.py`. Each stage writes to its own folder: `data/raw`, `data/clean`, `data/processed`, `data/dashboard`. A full run on the three real files takes about one and a half minutes.
- **Dashboard:** static HTML, CSS and JavaScript modules with D3 v7; no build step and no server code. It loads about 4 MB of JSON.
- **Code structure** (`front/`, described in `front/README.md`): `config.js` (data folder, year colours, ramps, the measures the map can show), `state.js` (shared state, publish–subscribe, URL sync), `data.js` (loading and lookups), `charts/` (one module per figure plus `shared.js` for tables, legends and colour scales), `app/` (filter bar, filter chips, table toggles, tooltip, rendering) and `main.js` (entry point). Stylesheets are split by role in `front/css/`. A figure module returns one `render()` function that reads the state; it never calls another figure directly.
- **Deployment:** a GitHub Actions workflow copies `index.html`, `front/` and `data/dashboard/` (nothing else) into the site and publishes it to GitHub Pages on every push to `main`.

## 5. Findings

Each finding states how certain we are. Descriptive figures are exact for this dataset; explanations of *why* are interpretations.

### F1. Mathematics fell sharply in the first new-curriculum exam and partly recovered

The national Mathematics mean was 6.45 in 2024, 4.78 in 2025 and 5.65 in 2026. The share of scores below 5 went from 17.5% to 56.4% and back to 38.0%; the share of 8 or more from 19.0% to 5.5% to 15.6%. Measured as the distance between whole distributions (Wasserstein-1), Mathematics moved 1.67 points from 2024 to 2025, the largest shift of any subject sat in both curricula.

*Certainty:* the shift is certain for this data. It reflects a new exam format and new content, so it does not show that students became weaker. The partial recovery in 2026 is consistent with teachers and students adapting to the format, but the data alone cannot separate that from a change in exam difficulty.

![Figure 2. Score distribution of Mathematics, 2024–2026, as the share of candidates in each 1-point band.](figures/fig2_score_distribution.png)

*Figure 2. Mathematics score distribution by year. The 2025 distribution (orange) sits clearly to the left of 2024 (teal).*

### F2. When electives became a choice, Biology lost four in five candidates

Under the old curriculum, candidates sat fixed blocks (natural sciences or social sciences). In 2024, 342,378 candidates sat Biology; in 2025 only 69,895 chose it (−80%), and 68,923 in 2026. Physics, by contrast, held steady (345,615 → 347,599 → 385,930). Foreign language went from 912,705 candidates (compulsory in 2024) to 357,723 when it became an elective. History + Geography was the most common pair of electives: 26.3% of two-elective candidates in 2025 and 22.9% in 2026, followed by Physics + Chemistry (14.3%, 14.5%).

*Certainty:* high for the counts. Their interpretation as a preference for lighter or social-science subjects is plausible but not tested here.

![Figure 3. The ten most common pairs of electives in 2026, compared with 2025.](figures/fig3_elective_combinations.png)

*Figure 3. Share of two-elective candidates choosing each pair, 2025 and 2026.*

### F3. Elective choices differ strongly between provinces

In 2026, Physics + Chemistry was chosen by 24.5% of candidates in Ninh Bình but only 5.8% in Sơn La. History + Geography ranged from 12.4% (Huế) to 39.8% (Điện Biên). Foreign language + Physics ranged from 2.4% (Điện Biên) to 23.9% (Hồ Chí Minh City). The six provinces choosing History + Geography most often are all in the north and north-central region (Điện Biên, Lạng Sơn, Cao Bằng, Hà Tĩnh, Phú Thọ, Thanh Hóa, 34–40%), while Huế, Hồ Chí Minh City and Đà Nẵng are among the four lowest (12–17%). The big cities lead instead on Foreign language + Physics (Hồ Chí Minh City 23.9%, Hà Nội 16.8%, Đà Nẵng 15.2%). The four provinces that choose Foreign language + Physics least are all in the northern mountains (Lai Châu, Tuyên Quang, Sơn La, Điện Biên, 2.4–4.4%).

*Certainty:* high for the shares (every province has thousands of candidates).

![Figure 4. Tile map and ranking of the share of candidates choosing Physics + Chemistry, 2026.](figures/fig4_map_physics_chemistry.png)

*Figure 4. Selecting Physics + Chemistry in the elective view recolours the map and re-sorts the ranking (2026).*

### F4. Provincial differences in Mathematics are large and stable

The gap between the highest and the lowest provincial Mathematics mean was 2.0 points in 2024 (Ninh Bình 7.10, Cao Bằng 5.10), 1.78 in 2025 (Ninh Bình 5.41, Sơn La 3.63) and 2.02 in 2026 (Ninh Bình 6.26, Sơn La 4.25). Ninh Bình ranked first in all three years.

The ranking is robust:
- **Across measures:** in 2026, ranking provinces by the mean agrees with ranking by the median (ρ = 0.99), by the share below 5 (ρ = 0.99) and by the share of 8 or more (ρ = 0.94).
- **Across years:** comparing standardised scores (province mean minus national mean, divided by the national sd) so that a harder exam does not move everyone, the order has ρ = 0.93 from 2024 to 2025 and ρ = 0.98 from 2025 to 2026; no province moved more than 9 places.
- **Precision:** the 95% confidence interval of a provincial Mathematics mean is at most about ±0.05 points, far smaller than the differences between provinces.

*Certainty:* high. The data describe provinces, not schools or students, and say nothing about causes (income, urbanisation, teacher supply).

![Figure 5. Provinces ranked by mean Mathematics score, 2026, with the robustness note.](figures/fig5_ranking_math.png)

*Figure 5. Provincial ranking for Mathematics, 2026. The note under the chart reports how stable the order is across measures and years.*

### F5. Provincial rankings for electives are not comparable across the curriculum change

For compulsory or widely taken subjects, provincial rankings barely moved from 2024 to 2025 (Mathematics ρ = 0.93, History ρ = 0.93). For electives that lost many candidates, rankings were reshuffled: English ρ = 0.44, Chemistry ρ = 0.51, Biology ρ = −0.21 (Hà Nội rose 29 places in Biology; Tuyên Quang fell 32). The likely explanation is **selection**: once Biology became optional, the students who chose it were a different group, and that group differed from province to province. Within the new curriculum (2025 → 2026) the same subjects were stable again (Biology ρ = 0.91, Chemistry ρ = 0.88).

*Certainty:* the instability is certain; selection is the most likely explanation, but we cannot observe the individual choices behind it. Practical consequence: do not compare a province's elective ranking across 2024 and 2025. The dashboard shows a warning under the ranking when this applies.

### F6. Within the new curriculum, exam difficulty moves more than provinces do

From 2025 to 2026 several national means moved by more than a point: Economics and law fell from 7.69 to 5.02 (share of 8 or more: 49.1% → 1.2%), Geography from 6.63 to 5.10, Physics from 6.99 to 5.56. Such swings across the whole country in one year are far larger than any provincial difference, which suggests that exam difficulty varied considerably between years. Comparing raw scores across years is therefore unreliable; comparisons within a year, or standardised as in F4, are safer.

*Certainty:* high for the figures; the difficulty interpretation is an inference (the same students did not sit both exams).

### F7. Under the new curriculum, scores in related subjects move together much more closely

Among candidates who sat both subjects, the correlation between Physics and Chemistry rose from r = 0.39 in 2024 to 0.75 in 2025 (0.74 in 2026); between Mathematics and Biology from 0.30 to 0.74 (0.76); between Mathematics and Physics from 0.56 to 0.71 (0.73). Mathematics and Foreign language went the other way (0.57 → 0.48). In 2024, natural-science candidates sat Physics, Chemistry and Biology together; from 2025, candidates chose two electives, so those who sit Mathematics and Biology are a small, self-selected group (about 69,000), largely students aiming for medical schools.

*Certainty:* the coefficients are exact for this data (each one quoted here rests on at least 44,000 candidates). The rise is most likely driven by selection (who sits both subjects changed), possibly reinforced by the new question formats; the data cannot separate the two.

![Figure 6. Correlation between subjects, 2026.](figures/fig6_correlations.png)

*Figure 6. Correlation between every pair of subjects in 2026. Empty cells: fewer than 500 candidates sat both subjects.*

### F8. One province stands out in Literature: Vĩnh Long

Ranking provinces by how far their whole score distribution lies from the national one picks out Vĩnh Long in Literature 2026 as the most unusual case of any subject and year (distance 1.50 points). Its mean was 5.00 against 6.50 nationally, 40.2% of its candidates scored below 5 (national 11.1%), and only 0.15% scored 8 or more (national 13.6%). The pattern predates the merger: in 2025 the former Vĩnh Long province (mean 5.98) was already far below the two provinces merged with it, Bến Tre (6.93) and Trà Vinh (7.36). In other subjects Vĩnh Long is below average but within the usual provincial range (Mathematics 5.13 against 5.65, 25th of 34; History 5.97 against 6.19, 24th), whereas in Literature it is last by a wide margin, 0.39 points below the next province (Sơn La, 5.39).

*Certainty:* the figures are exact for this data. Literature is the only essay subject and is marked by provincial marking boards, so stricter marking is a plausible explanation, but we cannot verify it, and a data problem in the crawled records cannot be ruled out. We report it as an anomaly worth checking against official provincial results, not as a conclusion.

## 6. Evaluation

### 6.1 Data correctness

See Section 2.3: `verify.py` 0 FAIL on the real data and 13 passing automated tests. In addition, the four key-finding cards compute their numbers in the browser from the same JSON files; we checked each against `summary.csv` and `choices.csv`.

### 6.2 Functional testing

We tested every interaction in a desktop browser at 1400 px and 800 px wide and in a 375 px mobile view: selecting provinces on the map and in the ranking, brushing score ranges, selecting elective pairs, the key-finding cards, the year buttons, subject and measure menus, chips, *Reset all*, the table views, and restoring a view from a URL (including an invalid combination such as an elective pair in 2024, which shows an explanatory message). The browser console showed no errors.

### 6.3 Heuristic evaluation (Nielsen's ten heuristics)

| Heuristic | How the dashboard addresses it | Remaining issue |
|---|---|---|
| Visibility of system status | Chips show every active filter; the selected year button and province are highlighted; subtitles state what is shown | – |
| Match with the real world | Scores on the familiar 0–10 scale; Vietnamese province names | Subject names are in English |
| User control and freedom | Every selection can be undone by clicking again, removing its chip, or *Reset all*; browser Back works through the URL | – |
| Consistency and standards | The same province colour, hover and click behaviour in the map and the ranking | – |
| Error prevention | Subjects not sat in a year are marked "(not in …)"; impossible combinations show a message instead of an empty chart | – |
| Recognition rather than recall | Labels on every axis and legend; tooltips repeat the year and subject | – |
| Flexibility and efficiency | Shareable URLs; keyboard access to tiles and bars; table views | No keyboard alternative to brushing a score range |
| Aesthetic and minimalist design | One accent colour; direct labels only for the top, bottom and selected item | The page is long on mobile |
| Help users recognise and recover from errors | Clear messages when a selection has no data | – |
| Help and documentation | *About the data* explains every processing rule and caveat; notes under each chart | – |

### 6.4 User testing

<!-- Run the protocol in Appendix B (docs/user_test_protocol.md) with at least five people outside the
     team and fill in the tables from what you recorded. Never enter numbers that were not measured. -->

We ran the protocol in Appendix B with …………… participants (……………) on ……………. Each session took about …………… minutes. The tasks were T1 to T5 in Appendix B; each cell gives success (✓ or ✗) and time in seconds.

| Participant | T1 | T2 | T3 | T4 | T5 | SUS |
|---|---|---|---|---|---|---:|
| P1 | …………… | …………… | …………… | …………… | …………… | …………… |
| P2 | …………… | …………… | …………… | …………… | …………… | …………… |
| P3 | …………… | …………… | …………… | …………… | …………… | …………… |
| P4 | …………… | …………… | …………… | …………… | …………… | …………… |
| P5 | …………… | …………… | …………… | …………… | …………… | …………… |

| | T1 | T2 | T3 | T4 | T5 |
|---|---:|---:|---:|---:|---:|
| Success rate | …………… | …………… | …………… | …………… | …………… |
| Median time (s) | …………… | …………… | …………… | …………… | …………… |

Mean SUS score: …………… (68 is about average; above 80 is good).

| Problem observed | Participants | What we changed |
|---|---:|---|
| …………… | …………… | …………… |
| …………… | …………… | …………… |
| …………… | …………… | …………… |

## 7. Limitations

- **Crawled data.** The scores come from public look-up pages, not from the Ministry. Our totals may differ slightly from official statistics, and candidates whose results were not published are missing.
- **Different curricula.** 2024 and 2025–2026 differ in subjects, formats and who sits each elective. We describe distribution shifts, not changes in ability (F1, F5).
- **Province merger.** 2024 and 2025 provincial figures are re-aggregated to the 34 new provinces. Values for a merged province are the combined result of its former provinces and may hide differences between them.
- **Elective combinations** use candidates who sat exactly two electives (98.5–99.1%).
- **No causal claims.** The data contain no information on schools, income or teaching, so we do not explain provincial differences.
- **Confidence intervals** assume independent scores; candidates in the same school are not independent, so the true uncertainty is somewhat larger. Even doubled, the intervals stay much smaller than the provincial differences in F4.
- **Rounding.** Shares are rounded for display; the underlying files keep four decimals.

## 8. Conclusion

The 2018 curriculum changed the exam in two visible ways: score distributions shifted (most strongly in Mathematics, and from year to year in several electives), and candidate choices concentrated on History + Geography, with strong regional differences. Provincial differences in core subjects persisted through the change and are robust to the measure used. The main methodological lesson is that elective-subject results cannot be compared naively across the curriculum change, because the students who choose each subject changed. The dashboard makes these patterns explorable, and every number in it can be traced back to a verified, reproducible pipeline.

## 9. Use of AI tools

<!-- Check that this paragraph states exactly what your team did, and edit it if not. -->

We used Claude (Anthropic) as a coding and writing assistant: to draft the data-processing and verification scripts, the dashboard code and parts of this report. Every script was run on the real data by the team, every figure in this report was checked against the output files, and design decisions (research questions, chart types, colour roles) were discussed and approved by the team. Text generated with AI assistance was edited by the team, and we take responsibility for all content.

Other AI tools used, and for what: ……………

Reviewed and approved by all members: …………… (date)

## 10. Team contributions

<!-- One row per member with concrete tasks, for example "wrote scripts/03_clean_merge.py and
     verify.py; Sections 2 and 7". Avoid "100% each". -->

| Member | Student ID | Main contributions | Share of work |
|---|---|---|---:|
| …………… | …………… | …………… | …………… |
| …………… | …………… | …………… | …………… |
| …………… | …………… | …………… | …………… |
| …………… | …………… | …………… | …………… |

## References

1. sdgedfegw. *du-lieu-diem-thi* (dataset of Vietnamese national exam scores). GitHub, MIT License. https://github.com/sdgedfegw/du-lieu-diem-thi
2. Ministry of Education and Training of Vietnam. *Circular 32/2018/TT-BGDĐT on the general education curriculum* (2018 curriculum).
3. National Assembly of Vietnam. *Resolution 202/2025/QH15 on the rearrangement of provincial-level administrative units* (2025).
4. Bostock, M., Ogievetsky, V., Heer, J. (2011). D³: Data-Driven Documents. *IEEE Transactions on Visualization and Computer Graphics*, 17(12), 2301–2309.
5. Segel, E., Heer, J. (2010). Narrative visualization: Telling stories with data. *IEEE Transactions on Visualization and Computer Graphics*, 16(6), 1139–1148.
6. Munzner, T. (2014). *Visualization Analysis and Design*. CRC Press.
7. Nielsen, J. (1994). *10 Usability Heuristics for User Interface Design*. Nielsen Norman Group.
8. Brooke, J. (1996). SUS: A "quick and dirty" usability scale. In *Usability Evaluation in Industry*, 189–194.
9. Do Vuong, P. (2022). *[Visualization] Vietnam National High School* (Kaggle notebook). https://www.kaggle.com/code/phuc16102001/visualization-vietnam-national-high-school
10. Prata, M. (2023). *Vietnam College Entrance Scores* (Kaggle notebook). https://www.kaggle.com/code/mpwolke/vietnam-college-entrance-scores

## Appendix A. Project workflow

See `docs/project_workflow.md`.

## Appendix B. User test protocol

See `docs/user_test_protocol.md`.
