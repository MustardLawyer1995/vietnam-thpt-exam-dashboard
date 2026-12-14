// Entry point: loads the data, restores the view from the URL, builds the filter bar
// and the figures, and starts rendering.
import { readUrl } from "./state.js";
import { renderProject } from "./project.js";
import { loadData } from "./data.js";
import { METRICS } from "./config.js";
import { createControls } from "./app/controls.js";
import { createFilterChips } from "./app/filters.js";
import { initTableToggles } from "./app/figures.js";
import { startRendering } from "./app/render.js";
import {
  createStory, createMap, createHistogram, createChoices, createRank, createDetail, createCorrelations,
} from "./charts/index.js";

async function main() {
  renderProject();
  let data;
  try {
    data = await loadData();
  } catch (err) {
    document.querySelector("main").innerHTML =
      `<p class="empty">Could not load the data files (${err.message}). ` +
      "Serve the project folder over HTTP, for example with <code>python -m http.server</code>, " +
      "instead of opening index.html directly.</p>";
    return;
  }

  readUrl({
    years: data.years,
    subjects: data.subjects,
    metrics: Object.keys(METRICS),
    provinces: data.provinces.map((p) => p.code),
    combos: [...new Set(data.choices.map((r) => r.combo))],
  });

  initTableToggles();
  startRendering([
    createControls(data),
    createFilterChips(data),
    createStory(data),
    createMap(data),
    createHistogram(data),
    createChoices(data),
    createRank(data),
    createDetail(data),
    createCorrelations(data),
  ]);
}

main();