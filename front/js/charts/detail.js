// Profile of the selected province: its mean score in every subject against the
// national mean (a dumbbell per subject), with its rank among the 34 provinces.
import * as d3 from "https://cdn.jsdelivr.net/npm/d3@7/+esm";
import { state } from "../state.js";
import { NATIONAL } from "./shared.js";
import { showTooltip, showTooltipAt, hideTooltip, ttRow, renderTable, setLegend, onResize, escapeHtml } from "./shared.js";

const PROVINCE = "#257de0";
const NATIONAL_INK = "#666666";
const f2 = d3.format(".2f");

export function createDetail(data) {
  const el = document.getElementById("detail");
  const svg = d3.select(el).append("svg");
  const message = d3.select(el).append("p").attr("class", "empty");

  function rankOf(year, key, code) {
    const means = data.provinces.map((p) => ({ code: p.code, mean: data.get(year, p.code, key)?.mean }))
      .filter((d) => d.mean != null).sort((a, b) => d3.descending(a.mean, b.mean));
    return { rank: means.findIndex((d) => d.code === code) + 1, of: means.length };
  }

  function render() {
    const code = state.province;
    const year = state.year;
    if (code == null) {
      document.getElementById("detail-subtitle").textContent = "";
      d3.select("#detail-legend").selectAll("*").remove();
      message.attr("hidden", null).text("Select a province on the map or in the ranking to compare it with the national figures.");
      svg.style("display", "none");
      renderTable(document.getElementById("detail-table"), [], []);
      return;
    }
    const name = data.provinceName(code);
    const rows = data.subjectsIn(year).map((key) => {
      const p = data.get(year, code, key);
      const n = data.get(year, NATIONAL, key);
      if (!p || !n) return null;
      return { key, label: data.subjectLabel[key], province: p.mean, national: n.mean, diff: p.mean - n.mean,
        n: p.n, ...rankOf(year, key, code) };
    }).filter(Boolean);
    const candidates = d3.max(rows, (r) => r.n) ?? 0;

    document.getElementById("detail-subtitle").textContent =
      `${name}, ${year}: mean score by subject against the national mean (about ${d3.format(",")(candidates)} candidates).`;
    setLegend("#detail-legend", [{ color: PROVINCE, label: name }, { color: NATIONAL_INK, label: "National mean", line: true }]);
    message.attr("hidden", true);
    svg.style("display", null);
    renderTable(document.getElementById("detail-table"),
      [{ key: "label", label: "Subject" }, { key: "province", label: name, num: true, format: f2 },
        { key: "national", label: "National", num: true, format: f2 },
        { key: "diff", label: "Difference", num: true, format: d3.format("+.2f") },
        { key: "rank", label: "Rank of 34", num: true }, { key: "n", label: "Candidates", num: true, format: d3.format(",") }],
      rows);

    const width = Math.max(300, el.clientWidth);
    const margin = { top: 8, right: 56, bottom: 26, left: 150 };
    const rowH = 24;
    const height = margin.top + rows.length * rowH + margin.bottom;
    svg.attr("viewBox", `0 0 ${width} ${height}`).attr("role", "group").attr("aria-label", `Subject profile of ${name}`);
    svg.selectAll("*").remove();

    const lo = Math.floor(d3.min(rows, (r) => Math.min(r.province, r.national)) - 0.5);
    const hi = Math.ceil(d3.max(rows, (r) => Math.max(r.province, r.national)) + 0.5);
    const x = d3.scaleLinear().domain([Math.max(0, lo), Math.min(10, hi)]).range([margin.left, width - margin.right]);
    const y = d3.scaleBand().domain(rows.map((r) => r.key)).range([margin.top, height - margin.bottom]).padding(0.3);

    svg.append("g").attr("class", "axis gridline").attr("transform", `translate(0,${height - margin.bottom})`)
      .call(d3.axisBottom(x).ticks(5).tickSize(-(height - margin.top - margin.bottom)));
    svg.append("text").attr("class", "axis-title").attr("x", width - margin.right).attr("y", height - 2)
      .attr("text-anchor", "end").text("Mean score");

    const g = svg.append("g").selectAll("g").data(rows).join("g").attr("class", "bar-row")
      .attr("transform", (d) => `translate(0,${y(d.key) + y.bandwidth() / 2})`).attr("tabindex", 0)
      .attr("aria-label", (d) => `${d.label}: ${f2(d.province)} against national ${f2(d.national)}, rank ${d.rank} of ${d.of}`);
    g.append("rect").attr("class", "row-bg").attr("x", 0).attr("y", -rowH / 2 + 1).attr("width", width).attr("height", rowH - 2).attr("rx", 3);
    // Flag small groups: a mean over a few hundred candidates is much less stable.
    g.append("text").attr("class", "label").attr("x", margin.left - 10).attr("y", 4).attr("text-anchor", "end")
      .text((d) => (d.n < 300 ? `${d.label} (n=${d.n})` : d.label));
    g.append("line").attr("x1", (d) => x(d.national)).attr("x2", (d) => x(d.province)).attr("stroke", "#c2c2c2").attr("stroke-width", 2);
    g.append("line").attr("x1", (d) => x(d.national)).attr("x2", (d) => x(d.national)).attr("y1", -7).attr("y2", 7)
      .attr("stroke", NATIONAL_INK).attr("stroke-width", 2);
    g.append("circle").attr("cx", (d) => x(d.province)).attr("r", 5).attr("fill", PROVINCE)
      .attr("stroke", "#ffffff").attr("stroke-width", 2);
    g.append("text").attr("class", "value-label").attr("x", width - margin.right + 6).attr("y", 4)
      .text((d) => d3.format("+.2f")(d.diff));

    const html = (d) => `<div class="tt-title">${escapeHtml(d.label)}, ${year}</div>` +
      ttRow(escapeHtml(name), f2(d.province), PROVINCE) + ttRow("National", f2(d.national), NATIONAL_INK) +
      ttRow("Difference", d3.format("+.2f")(d.diff)) + ttRow("Rank", `${d.rank} of ${d.of}`) +
      ttRow("Candidates", d3.format(",")(d.n));
    g.on("mousemove", (e, d) => showTooltip(e, html(d)))
      .on("mouseleave", hideTooltip)
      .on("focus", function (e, d) { showTooltipAt(this, html(d)); })
      .on("blur", hideTooltip);
  }
  onResize(el, render);
  return render;
}
