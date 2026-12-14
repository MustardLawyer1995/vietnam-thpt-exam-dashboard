// Score distribution of one subject: grouped columns per score band and year, as a
// percentage of the candidates who sat the subject, so years with different turnouts
// compare fairly.
//
// Why bands: the exams use different score grids (steps of 0.2 in 2024 Mathematics,
// 0.25 in many subjects, 0.05 under the 2018 curriculum, twelfths in Literature).
// Plotting every exact score creates a comb pattern that only reflects the grid.
// Bands of 0.5 points hold the same number of attainable scores for every grid except
// the 0.2 grid, so subjects that use it in any year get 1-point bands instead.
import * as d3 from "https://cdn.jsdelivr.net/npm/d3@7/+esm";
import { state, setState } from "../state.js";
import { NATIONAL } from "./shared.js";
import { yearColor, showTooltip, hideTooltip, ttRow, renderTable, setLegend, onResize } from "./shared.js";

const fmtPct = (v) => `${d3.format(".1f")(v)}%`;
const EPS = 1e-9;

function onGrid(score, step) {
  const r = score / step;
  return Math.abs(r - Math.round(r)) < 1e-6;
}

// 1-point bands if any year uses a 0.2 grid (values on 0.2 but off 0.25), else 0.5.
function bandWidth(hists) {
  const pointTwoGrid = hists.some((h) => h.every(([s]) => onGrid(s, 0.2)) && h.some(([s]) => !onGrid(s, 0.25)));
  return pointTwoGrid ? 1 : 0.5;
}

function toBands(h, width) {
  const n = Math.round(10 / width);
  const counts = new Array(n).fill(0);
  for (const [score, c] of h) counts[Math.min(n - 1, Math.floor(score / width + EPS))] += c;
  const total = d3.sum(counts);
  return counts.map((c, i) => ({ lo: i * width, hi: (i + 1) * width, n: c, pct: total ? (c / total) * 100 : 0 }));
}

export function createHistogram(data) {
  const el = document.getElementById("hist");
  const margin = { top: 18, right: 12, bottom: 34, left: 44 };
  const svg = d3.select(el).append("svg");
  const message = d3.select(el).append("p").attr("class", "empty").attr("hidden", true);

  function render() {
    const scope = state.province ?? NATIONAL;
    const place = scope === NATIONAL ? "Vietnam" : data.provinceName(scope);
    const label = data.subjectLabel[state.subject];
    const raw = data.years.map((year) => ({ year, h: data.hist(year, state.subject, scope) })).filter((d) => d.h);
    const width = raw.length ? bandWidth(raw.map((d) => d.h)) : 0.5;
    const series = raw.map(({ year, h }) => ({ year, total: d3.sum(h, (d) => d[1]), bands: toBands(h, width) }));

    document.getElementById("hist-subtitle").textContent =
      `${label}, ${place}: share of candidates in each ${width}-point band` +
      (series.length ? ` (${series.map((s) => `${s.year}: ${d3.format(",")(s.total)} candidates`).join("; ")}).` : ".");
    const meanOf = (year) => data.get(year, scope, state.subject)?.mean;
    setLegend("#hist-legend", series.map((s) => ({
      color: yearColor(s.year),
      label: `${s.year} · ${data.curriculum(s.year) === "GDPT2018" ? "2018" : "2006"} curriculum` +
        (meanOf(s.year) != null ? ` · mean ${d3.format(".2f")(meanOf(s.year))}` : ""),
    })));

    message.attr("hidden", series.length ? true : null).text(`No ${label} scores for ${place}.`);
    svg.style("display", series.length ? null : "none");
    const bandLabel = (b) => `${b.lo}–${b.hi === 10 ? 10 : b.hi}${b.hi === 10 ? "" : " (excl.)"}`;
    renderTable(document.getElementById("hist-table"),
      [{ key: "band", label: "Score band" },
        ...series.map((s) => ({ key: `y${s.year}`, label: `% in ${s.year}`, num: true, format: fmtPct }))],
      series.length ? series[0].bands.map((b, i) => Object.fromEntries([["band", bandLabel(b)],
        ...series.map((s) => [`y${s.year}`, s.bands[i].pct])])) : []);
    if (!series.length) return;

    const w = Math.max(300, el.clientWidth);
    const height = 250;
    svg.attr("viewBox", `0 0 ${w} ${height}`).attr("role", "img")
      .attr("aria-label", `Score distribution of ${label} in ${place} by year. A table view is available.`);
    svg.selectAll("*").remove();

    const x = d3.scaleLinear().domain([0, 10]).range([margin.left, w - margin.right]);
    const y = d3.scaleLinear().domain([0, d3.max(series, (s) => d3.max(s.bands, (b) => b.pct))]).nice()
      .range([height - margin.bottom, margin.top]);
    const years = series.map((s) => s.year);
    const inner = d3.scaleBand().domain(years).range([0, x(width) - x(0)]).paddingInner(0.12).paddingOuter(0.2);

    svg.append("g").attr("class", "axis gridline").attr("transform", `translate(${margin.left},0)`)
      .call(d3.axisLeft(y).ticks(4).tickFormat((v) => `${v}%`).tickSize(-(w - margin.left - margin.right)));
    svg.append("g").attr("class", "axis").attr("transform", `translate(0,${height - margin.bottom})`)
      .call(d3.axisBottom(x).ticks(10).tickSizeOuter(0));
    svg.append("text").attr("class", "axis-title").attr("x", w - margin.right).attr("y", height - 4)
      .attr("text-anchor", "end").text("Score");

    const focus = svg.append("rect").attr("fill", "#f2f2f2").attr("y", margin.top)
      .attr("height", height - margin.bottom - margin.top).attr("width", x(width) - x(0)).attr("display", "none");

    for (const s of series) {
      svg.append("g").selectAll("rect").data(s.bands).join("rect")
        .attr("x", (b) => x(b.lo) + inner(s.year)).attr("width", Math.max(1, inner.bandwidth()))
        .attr("y", (b) => Math.min(y(b.pct), height - margin.bottom - 1))
        .attr("height", (b) => Math.max(1, height - margin.bottom - y(b.pct)))
        .attr("rx", Math.min(2, inner.bandwidth() / 2))
        .attr("fill", yearColor(s.year));
    }

    // Dashed line at each year's mean (idea adapted from a Kaggle notebook that marks the
    // mean on every score distribution); the value is in the legend, so no label collides.
    svg.append("g").selectAll("line").data(series.filter((s) => meanOf(s.year) != null)).join("line")
      .attr("x1", (s) => x(meanOf(s.year))).attr("x2", (s) => x(meanOf(s.year)))
      .attr("y1", margin.top).attr("y2", height - margin.bottom)
      .attr("stroke", (s) => yearColor(s.year)).attr("stroke-width", 2).attr("stroke-dasharray", "4 3");

    const brush = d3.brushX().extent([[margin.left, margin.top], [w - margin.right, height - margin.bottom]])
      .on("end", (event) => {
        if (!event.sourceEvent) return; // programmatic move
        if (!event.selection) { setState({ range: null }); return; }
        const snap = (v) => Math.round(v / width) * width;
        const [lo, hi] = event.selection.map((px) => snap(x.invert(px)));
        // A brushed range replaces a selected elective combination on the map.
        setState({ range: hi > lo ? [Math.max(0, lo), Math.min(10, hi)] : null, combo: null });
      });
    const gb = svg.append("g").attr("class", "brush").call(brush);
    if (state.range) gb.call(brush.move, state.range.map(x));

    gb.on("pointermove.tip", (event) => {
      const [px] = d3.pointer(event);
      const i = Math.max(0, Math.min(series[0].bands.length - 1, Math.floor(x.invert(px) / width)));
      const band = series[0].bands[i];
      focus.attr("display", null).attr("x", x(band.lo));
      let html = `<div class="tt-title">${label}, scores ${bandLabel(band)}</div>`;
      for (const s of series) {
        html += ttRow(String(s.year), `${fmtPct(s.bands[i].pct)} (${d3.format(",")(s.bands[i].n)})`, yearColor(s.year));
      }
      showTooltip(event, html);
    }).on("pointerleave.tip", () => { focus.attr("display", "none"); hideTooltip(); });
  }
  onResize(el, render);
  return render;
}
