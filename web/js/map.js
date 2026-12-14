// Tile-grid map of the 34 provinces. Each province is an equal-sized tile placed
// roughly where it lies, so provinces are compared as equal units regardless of area.
import * as d3 from "https://cdn.jsdelivr.net/npm/d3@7/+esm";
import { state, setState, setHover, onHover } from "./state.js";
import { provinceValues, colorScale, textOn } from "./measures.js";
import { showTooltip, showTooltipAt, hideTooltip, ttRow, renderTable, setGradientLegend, escapeHtml } from "./ui.js";

// code: [column, row, abbreviation]
const TILES = {
  12: [1, 0, "LCh"], 15: [2, 0, "LCa"], 8: [3, 0, "TQ"], 4: [4, 0, "CB"],
  11: [0, 1, "ĐB"], 14: [1, 1, "SL"], 25: [2, 1, "PT"], 19: [3, 1, "TN"], 20: [4, 1, "LS"],
  1: [2, 2, "HN"], 24: [3, 2, "BN"], 22: [4, 2, "QN"],
  37: [2, 3, "NB"], 33: [3, 3, "HY"], 31: [4, 3, "HP"],
  38: [2, 4, "TH"],
  40: [2, 5, "NA"],
  42: [2, 6, "HT"],
  44: [3, 7, "QT"],
  46: [3, 8, "Huế"],
  48: [4, 9, "ĐN"],
  51: [4, 10, "QNg"],
  52: [4, 11, "GL"],
  66: [4, 12, "ĐL"],
  68: [3, 13, "LĐ"], 56: [4, 13, "KH"],
  80: [1, 14, "TNi"], 79: [2, 14, "HCM"], 75: [3, 14, "ĐNa"],
  91: [0, 15, "AG"], 82: [1, 15, "ĐT"], 86: [2, 15, "VL"],
  96: [0, 16, "CM"], 92: [1, 16, "CT"],
};

export function createMap(data) {
  const el = document.getElementById("map");
  const size = 36;
  const gap = 3;
  const cols = 5;
  const rows = 17;
  const svg = d3.select(el).append("svg")
    .attr("viewBox", `0 0 ${cols * (size + gap)} ${rows * (size + gap)}`)
    .attr("role", "group").attr("aria-label", "Tile map of Vietnam's 34 provinces");
  const message = d3.select(el).append("p").attr("class", "empty").attr("hidden", true);

  const tiles = svg.selectAll("g.tile").data(data.provinces.filter((p) => TILES[p.code]), (d) => d.code)
    .join("g").attr("class", "tile")
    .attr("transform", (d) => `translate(${TILES[d.code][0] * (size + gap)},${TILES[d.code][1] * (size + gap)})`)
    .attr("tabindex", 0).attr("role", "button");
  tiles.append("rect").attr("width", size).attr("height", size).attr("rx", 4);
  tiles.append("text").attr("x", size / 2).attr("y", size / 2 + 3.5).attr("text-anchor", "middle")
    .text((d) => TILES[d.code][2]);

  let current = null;
  const html = (d) => {
    const row = current.rows.find((r) => r.code === d.code);
    let out = `<div class="tt-title">${escapeHtml(d.name)}</div>`;
    out += ttRow(current.mode === "metric" ? "Value" : "Share", row?.value == null ? "no data" : current.format(row.value));
    if (current.national != null) out += ttRow("National", current.format(current.national));
    if (row?.n) out += ttRow("Candidates", d3.format(",")(row.n));
    return out;
  };
  const toggle = (d) => setState({ province: state.province === d.code ? null : d.code });

  tiles
    .on("mouseenter", (e, d) => setHover(d.code))
    .on("mousemove", (e, d) => showTooltip(e, html(d)))
    .on("mouseleave", () => { setHover(null); hideTooltip(); })
    .on("focus", function (e, d) { setHover(d.code); showTooltipAt(this, html(d)); })
    .on("blur", () => { setHover(null); hideTooltip(); })
    .on("click", (e, d) => toggle(d))
    .on("keydown", (e, d) => {
      if (e.key === "Enter" || e.key === " ") { e.preventDefault(); toggle(d); }
    });

  onHover((code) => tiles.classed("hovered", (d) => d.code === code));

  function render() {
    current = provinceValues(data, state);
    document.getElementById("map-subtitle").textContent = current.title;
    const empty = !current.rows.length;
    message.attr("hidden", empty ? null : true).text(current.message ?? "");
    svg.style("display", empty ? "none" : null);
    d3.select("#map-legend").selectAll("*").remove();
    if (empty) {
      renderTable(document.getElementById("map-table"), [], []);
      return;
    }
    const color = colorScale(current);
    const byCode = new Map(current.rows.map((r) => [r.code, r]));
    tiles
      .classed("selected", (d) => d.code === state.province)
      .classed("nodata", (d) => byCode.get(d.code)?.value == null)
      .attr("aria-pressed", (d) => d.code === state.province)
      .attr("aria-label", (d) => {
        const v = byCode.get(d.code)?.value;
        return `${d.name}: ${v == null ? "no data" : current.format(v)}`;
      });
    tiles.select("rect").attr("fill", (d) => {
      const v = byCode.get(d.code)?.value;
      return v == null ? null : color(v);
    });
    tiles.select("text").attr("fill", (d) => {
      const v = byCode.get(d.code)?.value;
      return v == null ? "#666666" : textOn(color(v));
    });
    setGradientLegend("#map-legend", color, current.format, { diverging: current.diverging, title: current.title });
    renderTable(document.getElementById("map-table"),
      [{ key: "name", label: "Province" }, { key: "value", label: "Value", num: true, format: current.format },
        { key: "n", label: "Candidates", num: true, format: d3.format(",") }],
      [...current.rows].sort((a, b) => d3.descending(a.value, b.value)));
  }
  return render;
}
