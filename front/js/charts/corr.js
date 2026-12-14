// Correlation between subjects (lower-triangle heatmap) for the selected year.
// Idea adapted from public Kaggle notebooks on Vietnamese exam scores that plot
// Mathematics against Physics and English, or a heatmap of subject correlations.
import * as d3 from "https://cdn.jsdelivr.net/npm/d3@7/+esm";
import { state, setState } from "../state.js";
import { showTooltip, showTooltipAt, hideTooltip, ttRow, renderTable, setGradientLegend, onResize } from "./shared.js";
import { textOn } from "./shared.js";

const SHORT = {
  math: "Math", literature: "Literature", foreign_language: "Foreign lang.", physics: "Physics",
  chemistry: "Chemistry", biology: "Biology", history: "History", geography: "Geography",
  civics: "Civics", economics_law: "Econ. & law", informatics: "Informatics",
  tech_industrial: "Tech (ind.)", tech_agricultural: "Tech (agr.)",
};
const DIVERGING = ["#a32b2c", "#ec4647", "#f6b9b9", "#efefef", "#b6d5f8", "#2370cd", "#0e3d7e"];
const fmtR = d3.format(".2f");

export function createCorrelations(data) {
  const el = document.getElementById("corr");
  const svg = d3.select(el).append("svg");
  const message = d3.select(el).append("p").attr("class", "empty").attr("hidden", true);
  const color = d3.scaleDiverging(d3.interpolateRgbBasis(DIVERGING)).domain([-1, 0, 1]);
  setGradientLegend("#corr-legend", color, fmtR, { diverging: true, title: "Correlation (r)" });

  function render() {
    const c = data.correlations?.[state.year];
    const subtitle = document.getElementById("corr-subtitle");
    if (!c) {
      subtitle.textContent = "";
      message.attr("hidden", null).text(data.correlations ? `No correlation data for ${state.year}.` : "Correlation data not available.");
      svg.style("display", "none");
      renderTable(document.getElementById("corr-table"), [], []);
      return;
    }
    // Keep subjects with at least one usable pair.
    const idx = c.keys.map((k, i) => i).filter((i) => c.r[i].some((v, j) => j !== i && v != null));
    const keys = idx.map((i) => c.keys[i]);
    const pairs = [];
    idx.forEach((i, a) => idx.forEach((j, b) => {
      if (b < a && c.r[i][j] != null) pairs.push({ row: c.keys[i], col: c.keys[j], a, b, r: c.r[i][j], n: c.n[i][j] });
    }));
    const strongest = d3.greatest(pairs, (p) => p.r);
    subtitle.textContent = `Pearson correlation between scores, ${state.year}, Vietnam` +
      (strongest ? `. Strongest pair: ${data.subjectLabel[strongest.row]} and ${data.subjectLabel[strongest.col]} (r = ${fmtR(strongest.r)}).` : ".");
    message.attr("hidden", true);
    svg.style("display", null);

    renderTable(document.getElementById("corr-table"),
      [{ key: "pair", label: "Subjects" }, { key: "r", label: "r", num: true, format: fmtR },
        { key: "n", label: "Candidates with both", num: true, format: d3.format(",") }],
      [...pairs].sort((p, q) => q.r - p.r).map((p) => ({
        pair: `${data.subjectLabel[p.row]} × ${data.subjectLabel[p.col]}`, r: p.r, n: p.n })));

    const width = Math.max(280, el.clientWidth);
    const left = 84, bottom = 70, top = 4;
    const cell = Math.floor(Math.min(40, (width - left - 8) / Math.max(1, keys.length - 1)));
    const height = top + cell * (keys.length - 1) + bottom;
    svg.attr("viewBox", `0 0 ${width} ${height}`).attr("role", "group")
      .attr("aria-label", `Correlation between subjects, ${state.year}. A table view is available.`);
    svg.selectAll("*").remove();

    // Rows: subjects 1..k-1; columns: subjects 0..k-2 (lower triangle without the diagonal).
    const x = (b) => left + b * cell;
    const y = (a) => top + (a - 1) * cell;
    svg.append("g").selectAll("text").data(keys.slice(1)).join("text")
      .attr("class", (k) => `corr-label${k === state.subject ? " current" : ""}`)
      .attr("x", left - 6).attr("y", (k, i) => y(i + 1) + cell / 2 + 4).attr("text-anchor", "end")
      .text((k) => SHORT[k] ?? k);
    svg.append("g").selectAll("text").data(keys.slice(0, -1)).join("text")
      .attr("class", (k) => `corr-label${k === state.subject ? " current" : ""}`)
      .attr("transform", (k, i) => `translate(${x(i) + cell / 2 + 4},${y(keys.length - 1) + cell + 8}) rotate(-45)`)
      .attr("text-anchor", "end").text((k) => SHORT[k] ?? k);

    // Empty cells: fewer than 500 candidates sat both subjects.
    const slots = keys.flatMap((_, a) => keys.slice(0, a).map((__, b) => ({ a, b })));
    svg.append("g").selectAll("rect").data(slots).join("rect")
      .attr("x", (s) => x(s.b) + 1).attr("y", (s) => y(s.a) + 1)
      .attr("width", cell - 2).attr("height", cell - 2).attr("rx", 3).attr("fill", "#f4f4f4")
      .append("title").text("Too few candidates sat both subjects");

    const html = (p) => `<div class="tt-title">${data.subjectLabel[p.row]} × ${data.subjectLabel[p.col]}, ${state.year}</div>` +
      ttRow("Correlation", `r = ${fmtR(p.r)}`) + ttRow("Candidates with both", d3.format(",")(p.n));
    const pick = (p) => setState({ subject: p.row === state.subject ? p.col : p.row, range: null });
    const g = svg.append("g").selectAll("g").data(pairs).join("g")
      .attr("class", (p) => `corr-cell${p.row === state.subject || p.col === state.subject ? " active" : ""}`)
      .attr("tabindex", 0).attr("role", "button")
      .attr("aria-label", (p) => `${data.subjectLabel[p.row]} and ${data.subjectLabel[p.col]}: r = ${fmtR(p.r)}`);
    g.append("rect").attr("x", (p) => x(p.b) + 1).attr("y", (p) => y(p.a) + 1)
      .attr("width", cell - 2).attr("height", cell - 2).attr("rx", 3).attr("fill", (p) => color(p.r));
    if (cell >= 28) {
      g.append("text").attr("class", "corr-value").attr("text-anchor", "middle")
        .attr("x", (p) => x(p.b) + cell / 2).attr("y", (p) => y(p.a) + cell / 2 + 3.5)
        .attr("fill", (p) => textOn(color(p.r))).text((p) => fmtR(p.r).replace(/^0/, ""));
    }
    g.on("mousemove", (e, p) => showTooltip(e, html(p))).on("mouseleave", hideTooltip)
      .on("focus", function (e, p) { showTooltipAt(this, html(p)); }).on("blur", hideTooltip)
      .on("click", (e, p) => pick(p))
      .on("keydown", (e, p) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); pick(p); } });
  }
  onResize(el, render);
  return render;
}
