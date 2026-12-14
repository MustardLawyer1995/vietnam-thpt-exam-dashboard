// Tile-grid map of the 34 provinces (layout in front/assets/province-tiles-34.json). Each province is an equal-sized tile placed
// roughly where it lies, so provinces are compared as equal units regardless of area.
import * as d3 from "https://cdn.jsdelivr.net/npm/d3@7/+esm";
import { state, setState, setHover, onHover } from "../state.js";
import { provinceValues, colorScale, textOn } from "./shared.js";
import { showTooltip, showTooltipAt, hideTooltip, ttRow, renderTable, setGradientLegend, escapeHtml } from "./shared.js";

export function createMap(data) {
  // Layout from front/assets/province-tiles-34.json: code -> [column, row, abbreviation]
  const { tiles: TILES, columns: cols, rows } = data.tiles;
  const el = document.getElementById("map");
  const size = 36;
  const gap = 3;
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
