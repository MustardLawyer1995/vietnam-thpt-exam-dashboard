// Ranked bars for the 34 provinces: the same values as the map, but exact and sortable.
import * as d3 from "https://cdn.jsdelivr.net/npm/d3@7/+esm";
import { state, setState, setHover, onHover } from "../state.js";
import { provinceValues } from "./shared.js";
import { showTooltip, showTooltipAt, hideTooltip, ttRow, renderTable, onResize, escapeHtml } from "./shared.js";

const BLUE = "#257de0";
const BLUE_SOFT = "#9dc8f7";
const RED = "#ec4647";
const RED_SOFT = "#f6b9b9";

const MEASURE_NAME = { median: "the median", pct_ge8: "the share scoring 8 or more", pct_lt5: "the share below 5" };

// One sentence on how much the ranking depends on the measure and on the year (scripts/04_process_stats.py).
function robustnessNote(data, s) {
  const a = data.analysis;
  if (!a) return "";
  const sens = a.ranking_sensitivity.filter((r) => r.year === s.year && r.key === s.subject);
  if (!sens.length) {
    return "Some provinces have too few candidates in this subject for a reliable ranking; read small differences with care.";
  }
  const parts = sens.map((r) => `${MEASURE_NAME[r.compared_with]} (ρ = ${r.spearman.toFixed(2)})`);
  const list = parts.length > 1 ? `${parts.slice(0, -1).join(", ")} and ${parts[parts.length - 1]}` : parts[0];
  let note = `Robustness: ranking by the mean agrees with ranking by ${list}.`;
  const stab = a.ranking_stability.find((r) => r.to === s.year && r.key === s.subject);
  if (stab) {
    note += ` Against ${stab.from}, the order of standardised scores has ρ = ${stab.spearman.toFixed(2)}`;
    note += stab.spearman < 0.7
      ? ", so the ranking changed a lot, largely because different students chose this subject."
      : `; the largest move was ${stab.max_rise_name} (up ${stab.max_rise} places).`;
  }
  return note;
}

export function createRank(data) {
  const el = document.getElementById("rank");
  const rowH = 18;
  const margin = { top: 26, right: 56, bottom: 8, left: 128 };
  const svg = d3.select(el).append("svg");
  const message = d3.select(el).append("p").attr("class", "empty").attr("hidden", true);
  let hoveredCode = null;

  onHover((code) => {
    hoveredCode = code;
    svg.selectAll("g.bar-row").classed("hovered", (d) => d.code === code);
  });

  function render() {
    const res = provinceValues(data, state);
    document.getElementById("rank-subtitle").textContent =
      res.rows.length ? `${res.title}. Provinces sorted from highest to lowest.` : "";
    const rows = res.rows.filter((r) => r.value != null).sort((a, b) => d3.descending(a.value, b.value));
    message.attr("hidden", rows.length ? true : null).text(res.message ?? "No data for this selection.");
    document.getElementById("rank-note").textContent =
      res.mode === "metric" && !["shape", "n"].includes(state.metric) ? robustnessNote(data, state) : state.metric === "shape" && res.mode === "metric"
        ? "Distance between the province's score distribution and the national one (Wasserstein-1, in score points): 0 means the same shape; a high value flags a shifted or unusually shaped distribution worth inspecting. Select a province to see its distribution." : "";
    // 95% confidence half-width of a provincial mean (normal approximation).
    const ciHalf = (code) => {
      const r = data.get(state.year, code, state.subject);
      return r && r.n > 1 ? (1.96 * r.std) / Math.sqrt(r.n) : null;
    };
    const showCi = res.mode === "metric" && (state.metric === "mean" || state.metric === "gap");
    svg.style("display", rows.length ? null : "none");
    renderTable(document.getElementById("rank-table"),
      [{ key: "rank", label: "Rank", num: true }, { key: "name", label: "Province" },
        { key: "value", label: "Value", num: true, format: res.format },
        ...(showCi ? [{ key: "ci", label: "95% CI ±", num: true, format: d3.format(".2f") }] : []),
        { key: "n", label: "Candidates", num: true, format: d3.format(",") }],
      rows.map((r, i) => ({ ...r, rank: i + 1, ci: showCi ? ciHalf(r.code) : null })));
    if (!rows.length) return;

    const width = Math.max(320, el.clientWidth);
    const height = margin.top + rows.length * rowH + margin.bottom;
    svg.attr("viewBox", `0 0 ${width} ${height}`).attr("role", "group")
      .attr("aria-label", `Province ranking: ${res.title}`);
    svg.selectAll("*").remove();

    const values = rows.map((r) => r.value);
    let x;
    if (res.diverging) {
      const m = d3.max(values, Math.abs);
      x = d3.scaleLinear().domain([-m, m]).nice();
    } else {
      x = d3.scaleLinear().domain([0, d3.max(values)]).nice();
    }
    x.range([margin.left, width - margin.right]);
    const y = d3.scaleBand().domain(rows.map((r) => r.code)).range([margin.top, height - margin.bottom]).padding(0.25);

    svg.append("g").attr("class", "axis gridline").attr("transform", `translate(0,${margin.top - 4})`)
      .call(d3.axisTop(x).ticks(5).tickFormat(res.format).tickSize(-(height - margin.top - margin.bottom + 4)));
    svg.select(".gridline").selectAll("text").attr("fill", "#666666");

    const sel = state.province;
    const g = svg.append("g").selectAll("g.bar-row").data(rows, (d) => d.code).join("g")
      .attr("class", "bar-row")
      .classed("selected", (d) => d.code === sel)
      .classed("hovered", (d) => d.code === hoveredCode)
      .attr("tabindex", 0).attr("role", "button")
      .attr("aria-pressed", (d) => d.code === sel)
      .attr("aria-label", (d, i) => `${i + 1}. ${d.name}: ${res.format(d.value)}`);
    g.append("rect").attr("class", "row-bg").attr("x", 0).attr("width", width)
      .attr("y", (d) => y(d.code) - 2).attr("height", y.bandwidth() + 4).attr("rx", 3);
    g.append("text").attr("class", "label").attr("x", margin.left - 8).attr("y", (d) => y(d.code) + y.bandwidth() / 2 + 4)
      .attr("text-anchor", "end").text((d) => d.name);
    const zero = x(res.diverging ? 0 : 0);
    g.append("rect")
      .attr("x", (d) => Math.min(zero, x(d.value)))
      .attr("y", (d) => y(d.code))
      .attr("height", y.bandwidth())
      .attr("width", (d) => Math.max(1, Math.abs(x(d.value) - zero)))
      .attr("rx", 2)
      .attr("fill", (d) => {
        const positive = !res.diverging || d.value >= 0;
        const emphasised = sel == null || d.code === sel;
        return positive ? (emphasised ? BLUE : BLUE_SOFT) : (emphasised ? RED : RED_SOFT);
      });

    // Direct labels only for the top, the bottom and the selected province.
    const labelled = new Set([rows[0].code, rows[rows.length - 1].code, sel]);
    g.filter((d) => labelled.has(d.code)).append("text").attr("class", "value-label")
      .attr("x", (d) => (d.value >= 0 || !res.diverging ? Math.max(x(d.value), zero) + 4 : Math.min(x(d.value), zero) - 4))
      .attr("text-anchor", (d) => (d.value >= 0 || !res.diverging ? "start" : "end"))
      .attr("y", (d) => y(d.code) + y.bandwidth() / 2 + 4)
      .text((d) => res.format(d.value));

    if (res.national != null && !res.diverging) {
      const nx = x(res.national);
      svg.append("line").attr("class", "crosshair").attr("x1", nx).attr("x2", nx)
        .attr("y1", margin.top - 2).attr("y2", height - margin.bottom);
      svg.append("text").attr("class", "axis-title").attr("x", nx + 4).attr("y", height - margin.bottom - 2)
        .text(`National ${res.format(res.national)}`);
    }

    const html = (d) => {
      const i = rows.indexOf(d);
      let out = `<div class="tt-title">${escapeHtml(d.name)}</div>`;
      out += ttRow("Value", res.format(d.value));
      if (showCi && ciHalf(d.code) != null) out += ttRow("95% CI", `± ${d3.format(".2f")(ciHalf(d.code))}`);
      out += ttRow("Rank", `${i + 1} of ${rows.length}`);
      if (res.national != null && !res.diverging) out += ttRow("National", res.format(res.national));
      if (d.n) out += ttRow("Candidates", d3.format(",")(d.n));
      return out;
    };
    const toggle = (d) => setState({ province: state.province === d.code ? null : d.code });
    g.on("mouseenter", (e, d) => setHover(d.code))
      .on("mousemove", (e, d) => showTooltip(e, html(d)))
      .on("mouseleave", () => { setHover(null); hideTooltip(); })
      .on("focus", function (e, d) { setHover(d.code); showTooltipAt(this, html(d)); })
      .on("blur", () => { setHover(null); hideTooltip(); })
      .on("click", (e, d) => toggle(d))
      .on("keydown", (e, d) => {
        if (e.key === "Enter" || e.key === " ") { e.preventDefault(); toggle(d); }
      });
  }
  onResize(el, render);
  return render;
}
