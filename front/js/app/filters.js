// Active-filter chips: one removable chip per selection (province, score range, electives).
import * as d3 from "https://cdn.jsdelivr.net/npm/d3@7/+esm";
import { state, setState } from "../state.js";
import { comboLabel } from "../charts/shared.js";

export function createFilterChips(data) {
  return function render() {
    const chips = [];
    if (state.province != null) chips.push({ text: `Province: ${data.provinceName(state.province)}`, clear: { province: null } });
    if (state.range) chips.push({ text: `Scores ${state.range[0]}–${state.range[1]}`, clear: { range: null } });
    if (state.combo) chips.push({ text: `Electives: ${comboLabel(data, state.combo)}`, clear: { combo: null } });
    d3.select("#active-chips").selectAll("button").data(chips).join("button")
      .attr("type", "button").attr("class", "chip")
      .attr("aria-label", (c) => `Remove filter ${c.text}`)
      .text((c) => c.text).on("click", (e, c) => setState(c.clear));
  };
}