// Most common elective combinations (two electives) in 2025 and 2026,
// for the country or the selected province.
import * as d3 from "https://cdn.jsdelivr.net/npm/d3@7/+esm";
import { state, setState } from "../state.js";
import { NATIONAL } from "./shared.js";
import { yearColor, showTooltip, showTooltipAt, hideTooltip, ttRow, renderTable, setLegend, onResize, escapeHtml } from "./shared.js";

const TOP = 10;
const SHORT = {
  foreign_language: "Foreign lang.",
  economics_law: "Econ. & law",
  tech_industrial: "Tech. (industrial)",
  tech_agricultural: "Tech. (agricultural)",
};
const pct = (v) => `${d3.format(".1f")(v)}%`;

export function createChoices(data) {
  const el = document.getElementById("choices");
  const svg = d3.select(el).append("svg");
  const years = data.choiceYears;
  const shortLabel = (combo) => combo.split("+").map((k) => SHORT[k] ?? data.subjectLabel[k] ?? k).join(" + ");
  const fullLabel = (combo) => combo.split("+").map((k) => data.subjectLabel[k] ?? k).join(" + ");

  function render() {
    const scope = state.province ?? NATIONAL;
    const place = scope === NATIONAL ? "Vietnam" : data.provinceName(scope);
    const latest = years[years.length - 1];
    const byYear = Object.fromEntries(years.map((y) => [y, new Map(data.combosFor(y, scope).map((r) => [r.combo, r]))]));
    let combos = [...byYear[latest].values()].sort((a, b) => d3.descending(a.pct, b.pct)).slice(0, TOP).map((r) => r.combo);
    if (state.combo && !combos.includes(state.combo)) combos = [...combos, state.combo];
    const rows = combos.map((combo) => ({
      combo, label: shortLabel(combo), full: fullLabel(combo),
      ...Object.fromEntries(years.map((y) => [`p${y}`, byYear[y].get(combo)?.pct ?? 0])),
      ...Object.fromEntries(years.map((y) => [`n${y}`, byYear[y].get(combo)?.n ?? 0])),
    }));

    document.getElementById("choices-subtitle").textContent =
      `${place}: share of candidates by pair of elective subjects, ${years.join(" and ")} (top ${TOP} in ${latest}).`;
    setLegend("#choices-legend", years.map((y) => ({ color: yearColor(y), label: String(y) })));
    renderTable(document.getElementById("choices-table"),
      [{ key: "full", label: "Combination" },
        ...years.flatMap((y) => [{ key: `p${y}`, label: `% ${y}`, num: true, format: pct },
          { key: `n${y}`, label: `Candidates ${y}`, num: true, format: d3.format(",") }])],
      rows);

    const width = Math.max(300, el.clientWidth);
    const margin = { top: 6, right: 48, bottom: 22, left: Math.min(190, width * 0.42) };
    const rowH = 26;
    const height = margin.top + rows.length * rowH + margin.bottom;
    svg.attr("viewBox", `0 0 ${width} ${height}`).attr("role", "group")
      .attr("aria-label", `Elective combinations in ${place}`);
    svg.selectAll("*").remove();

    const x = d3.scaleLinear().domain([0, d3.max(rows, (r) => d3.max(years, (y) => r[`p${y}`])) || 1]).nice()
      .range([margin.left, width - margin.right]);
    const yRow = d3.scaleBand().domain(rows.map((r) => r.combo)).range([margin.top, height - margin.bottom]).padding(0.12);
    const yBar = d3.scaleBand().domain(years).range([0, yRow.bandwidth()]).padding(0.18);

    svg.append("g").attr("class", "axis gridline").attr("transform", `translate(0,${height - margin.bottom})`)
      .call(d3.axisBottom(x).ticks(4).tickFormat((v) => `${v}%`).tickSize(-(height - margin.top - margin.bottom)));

    const g = svg.append("g").selectAll("g.bar-row").data(rows, (d) => d.combo).join("g")
      .attr("class", "bar-row").classed("selected", (d) => d.combo === state.combo)
      .attr("transform", (d) => `translate(0,${yRow(d.combo)})`)
      .attr("tabindex", 0).attr("role", "button").attr("aria-pressed", (d) => d.combo === state.combo)
      .attr("aria-label", (d) => `${d.full}: ${years.map((y) => `${y} ${pct(d[`p${y}`])}`).join(", ")}`);
    g.append("rect").attr("class", "row-bg").attr("x", 0).attr("width", width).attr("height", yRow.bandwidth()).attr("rx", 3);
    g.append("text").attr("class", "label").attr("x", margin.left - 8).attr("y", yRow.bandwidth() / 2 + 4)
      .attr("text-anchor", "end").text((d) => d.label);
    for (const y of years) {
      g.append("rect").attr("x", margin.left).attr("y", yBar(y)).attr("height", yBar.bandwidth())
        .attr("width", (d) => Math.max(1, x(d[`p${y}`]) - margin.left)).attr("rx", 2).attr("fill", yearColor(y));
    }
    g.append("text").attr("class", "value-label").attr("x", (d) => x(d[`p${latest}`]) + 4)
      .attr("y", yBar(latest) + yBar.bandwidth() / 2 + 4).text((d) => pct(d[`p${latest}`]));

    const html = (d) => `<div class="tt-title">${escapeHtml(d.full)}</div>` +
      years.map((y) => ttRow(String(y), `${pct(d[`p${y}`])} (${d3.format(",")(d[`n${y}`])})`, yearColor(y))).join("") +
      `<div class="tt-row"><span class="tt-key">Select to map it by province</span></div>`;
    const toggle = (d) => setState({ combo: state.combo === d.combo ? null : d.combo, range: null });
    g.on("mousemove", (e, d) => showTooltip(e, html(d)))
      .on("mouseleave", hideTooltip)
      .on("focus", function (e, d) { showTooltipAt(this, html(d)); })
      .on("blur", hideTooltip)
      .on("click", (e, d) => toggle(d))
      .on("keydown", (e, d) => {
        if (e.key === "Enter" || e.key === " ") { e.preventDefault(); toggle(d); }
      });
  }
  onResize(el, render);
  return render;
}
