// Entry point: loads the data, builds the filters and views, and wires them to the shared state.
import * as d3 from "https://cdn.jsdelivr.net/npm/d3@7/+esm";
import { state, setState, resetState, subscribe, readUrl } from "./state.js";
import { loadData } from "./data.js";
import { METRICS, comboLabel } from "./measures.js";
import { yearColor } from "./ui.js";
import { createMap } from "./map.js";
import { createRank } from "./rank.js";
import { createHistogram } from "./histogram.js";
import { createChoices } from "./choices.js";
import { createDetail } from "./detail.js";
import { createStory } from "./story.js";
import { createCorrelations } from "./correlations.js";

async function main() {
  let data;
  try {
    data = await loadData("data");
  } catch (err) {
    document.querySelector("main").innerHTML =
      `<p class="empty">Could not load the data files (${err.message}). ` +
      "Serve the <code>web</code> folder over HTTP, for example with <code>python -m http.server</code>, " +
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

  // Filters
  const yearButtons = d3.select("#year-buttons").selectAll("button").data(data.years).join("button")
    .attr("type", "button").attr("role", "radio")
    .on("click", (e, y) => setState({ year: y }));
  yearButtons.append("span").attr("class", "swatch").style("background", (y) => yearColor(y));
  yearButtons.append("span").text((y) => y);

  const subjectSelect = d3.select("#subject-select").on("change", (e) => setState({ subject: e.target.value }));
  subjectSelect.selectAll("option").data(data.subjects).join("option").attr("value", (k) => k);

  d3.select("#metric-select").on("change", (e) => setState({ metric: e.target.value, range: null, combo: null }))
    .selectAll("option").data(Object.entries(METRICS)).join("option")
    .attr("value", ([k]) => k).text(([, m]) => m.label);

  d3.select("#reset-button").on("click", resetState);

  // Table views
  d3.selectAll(".table-toggle").on("click", function () {
    const table = document.getElementById(`${this.dataset.view}-table`);
    table.hidden = !table.hidden;
    this.textContent = table.hidden ? "Table" : "Chart only";
    this.setAttribute("aria-expanded", String(!table.hidden));
  });

  function renderControls() {
    yearButtons.attr("aria-checked", (y) => String(y === state.year));
    subjectSelect.selectAll("option")
      .text((k) => {
        const missing = data.years.filter((y) => !data.subjectsIn(y).includes(k));
        return data.subjectLabel[k] + (missing.length ? ` (not in ${missing.join(", ")})` : "");
      });
    subjectSelect.property("value", state.subject);
    d3.select("#metric-select").property("value", state.metric);

    const chips = [];
    if (state.province != null) chips.push({ text: `Province: ${data.provinceName(state.province)}`, clear: { province: null } });
    if (state.range) chips.push({ text: `Scores ${state.range[0]}–${state.range[1]}`, clear: { range: null } });
    if (state.combo) chips.push({ text: `Electives: ${comboLabel(data, state.combo)}`, clear: { combo: null } });
    d3.select("#active-chips").selectAll("button").data(chips).join("button")
      .attr("type", "button").attr("class", "chip")
      .attr("aria-label", (c) => `Remove filter ${c.text}`)
      .text((c) => c.text).on("click", (e, c) => setState(c.clear));
  }

  const views = [
    renderControls,
    createStory(data),
    createMap(data),
    createHistogram(data),
    createChoices(data),
    createRank(data),
    createDetail(data),
    createCorrelations(data),
  ];
  const renderAll = () => views.forEach((render) => render());
  subscribe(renderAll);
  renderAll();
}

main();
