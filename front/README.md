# THPT exam dashboard — Frontend (`front/`)

Static ES-module dashboard built with D3 v7 (loaded from jsDelivr) over `data/dashboard/*.json` (34 provinces, exam years `2024` to `2026`, about 1.1 million candidates a year, aggregated data only).

## Run locally

From the repository root (the folder containing `index.html`, `data/`, and `front/`):

```bash
python3 -m http.server 8000 --bind 127.0.0.1
```

Open <http://127.0.0.1:8000/>. Opening `index.html` directly via `file://` blocks `fetch()`, so always use the local server.

## Data files used

| File | Used for |
|---|---|
| `summary.json` | Map, ranking, province profile, key-finding cards, filter labels |
| `hist/<year>.json` | Score distributions, score-range brush, "unusual distribution" measure on the map and ranking |
| `choices.json` | Elective-combination bars (2025 and 2026) |
| `meta.json` | Subject and province names, the 63 → 34 province table, processing notes |
| `analysis.json` | Ranking notes: how much a ranking depends on the measure and on the year; 95% confidence intervals |
| `correlations.json` | Subject-correlation heatmap and its table of pairs |

`summary.csv` and `choices.csv` are the same tables as CSV, for readers who want to download them.

## Architecture

- [`index.html`](../index.html) — Layout, filter bar, figure containers, "About this data" notes, footer.
- `front/css/*.css` — Plain stylesheets loaded in this order from `index.html` (the order is the cascade, so keep it):
  `base` (colour tokens, type, header, buttons) · `layout` (filter bar, chips, page grid and breakpoints) · `charts` (figure cards, legends, axes, map tiles, bars, brush, table views, correlation cells) · `story` (key-finding cards, reduced motion) · `components` (tooltip, footer).
- `front/js/config.js` — Data folder, national and unknown-province codes, year colours, colour ramps, and the measures the map can show (`METRICS`).
- `front/js/data.js` — Parallel `d3.json()` loading and lookups (provinces, subjects per year, histograms, elective combinations).
- `front/js/state.js` — Shared state (year, subject, measure, province, score range, elective combination), publish–subscribe, and URL query-parameter sync, so every view can be shared as a link.
- `front/js/charts/` — One module per figure, re-exported by `index.js`: `shared` (tables, legends, resizing, colour scales, `provinceValues()`, Wasserstein distance) · `overview` (key-finding cards) · `map` (tile-grid map of the 34 provinces) · `histogram` (score distributions with brush) · `choices` (elective combinations) · `rank` (province ranking and robustness note) · `detail` (province profile) · `corr` (subject-correlation heatmap).
- `front/js/app/` — UI wiring, one module per area: `controls` (year buttons, subject and measure menus, reset) · `filters` (active-filter chips) · `figures` (table-view toggles) · `tooltip` (shared tooltip) · `render` (redraw every view on a state change).
- `front/js/main.js` — Entry point: loads the data, restores the view from the URL, builds the controls and figures, first draw.
- `front/assets/province-tiles-34.json` — Tile-grid layout of the 34 provinces: for each new province code, its column, row and abbreviation. Every province is an equal tile, so provinces are compared as equal units whatever their area.
