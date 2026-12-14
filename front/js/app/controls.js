// Filter bar: year buttons, subject and measure menus, and "Reset all".
import * as d3 from "https://cdn.jsdelivr.net/npm/d3@7/+esm";
import { state, setState, resetState } from "../state.js";
import { METRICS, yearColor } from "../config.js";

export function createControls(data) {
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

  return function render() {
    yearButtons.attr("aria-checked", (y) => String(y === state.year));
    subjectSelect.selectAll("option").text((k) => {
      const missing = data.years.filter((y) => !data.subjectsIn(y).includes(k));
      return data.subjectLabel[k] + (missing.length ? ` (not in ${missing.join(", ")})` : "");
    });
    subjectSelect.property("value", state.subject);
    d3.select("#metric-select").property("value", state.metric);
  };
}