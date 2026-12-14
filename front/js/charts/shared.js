// Helpers shared by every chart: table views, legends, resizing, colour scales, and
// provinceValues(), which decides what the map and the ranking show.
import * as d3 from "https://cdn.jsdelivr.net/npm/d3@7/+esm";
import { NATIONAL, METRICS, BLUE_RAMP, DIVERGING, pct } from "../config.js";

export { NATIONAL, METRICS, YEAR_COLOR, yearColor } from "../config.js";
export { showTooltip, showTooltipAt, hideTooltip, ttRow, escapeHtml } from "../app/tooltip.js";

// Table view: columns = [{ key, label, num?, format? }]
export function renderTable(container, columns, rows) {
  const el = d3.select(container);
  el.selectAll("*").remove();
  if (!rows.length) {
    el.append("p").attr("class", "empty").text("No data for this selection.");
    return;
  }
  const table = el.append("table");
  table.append("thead").append("tr").selectAll("th").data(columns).join("th")
    .attr("class", (c) => (c.num ? "num" : null)).attr("scope", "col").text((c) => c.label);
  table.append("tbody").selectAll("tr").data(rows).join("tr").selectAll("td")
    .data((r) => columns.map((c) => ({ c, v: r[c.key] })))
    .join("td")
    .attr("class", (d) => (d.c.num ? "num" : null))
    .text((d) => (d.v == null ? "–" : d.c.format ? d.c.format(d.v) : d.v));
}

export function setLegend(container, items) {
  const el = d3.select(container);
  el.selectAll("*").remove();
  for (const it of items) {
    const item = el.append("span").attr("class", "legend-item");
    item.append("span").attr("class", it.line ? "legend-line" : "swatch").style("background", it.color);
    item.append("span").text(it.label);
  }
}

// Gradient legend for the map colour scale.
export function setGradientLegend(container, scale, format, { diverging = false, title = "" } = {}) {
  const el = d3.select(container);
  el.selectAll("*").remove();
  const width = 220;
  const svg = el.append("svg").attr("viewBox", `0 0 ${width} 38`).attr("width", width).attr("height", 38)
    .attr("role", "img").attr("aria-label", `Colour scale${title ? ` for ${title}` : ""}`);
  const id = `grad-${Math.random().toString(36).slice(2)}`;
  const grad = svg.append("defs").append("linearGradient").attr("id", id);
  const [d0, d1] = [scale.domain()[0], scale.domain()[scale.domain().length - 1]];
  d3.range(0, 1.0001, 0.1).forEach((t) => {
    grad.append("stop").attr("offset", `${t * 100}%`).attr("stop-color", scale(d0 + t * (d1 - d0)));
  });
  svg.append("rect").attr("x", 0).attr("y", 4).attr("width", width).attr("height", 10).attr("rx", 2)
    .attr("fill", `url(#${id})`);
  const ticks = diverging ? [d0, 0, d1] : [d0, (d0 + d1) / 2, d1];
  svg.selectAll("text").data(ticks).join("text").attr("class", "axis-title")
    .attr("x", (_, i) => (i === 0 ? 0 : i === 1 ? width / 2 : width)).attr("y", 30)
    .attr("text-anchor", (_, i) => (i === 0 ? "start" : i === 1 ? "middle" : "end"))
    .text((v) => format(v));
}

// Re-render on container resize (charts are sized to their card).
export function onResize(element, fn) {
  let last = 0;
  new ResizeObserver(([entry]) => {
    const w = Math.round(entry.contentRect.width);
    if (w && Math.abs(w - last) > 4) {
      last = w;
      fn();
    }
  }).observe(element);
}

// Returns { mode, title, format, diverging, national, rows: [{code, name, value, n}], message }
export function provinceValues(data, s) {
  const subjectLabel = data.subjectLabel[s.subject];

  if (s.combo) {
    const label = comboLabel(data, s.combo);
    if (!data.choiceYears.includes(s.year)) {
      return { mode: "combo", title: `Share choosing ${label}`, rows: [],
        message: `Elective combinations exist only from ${data.choiceYears[0]}, under the new curriculum. Pick ${data.choiceYears.join(" or ")}.` };
    }
    const nat = data.choice(s.year, NATIONAL, s.combo);
    const rows = data.provinces.map((p) => {
      const r = data.choice(s.year, p.code, s.combo);
      return { code: p.code, name: p.name, value: r ? r.pct : 0, n: r ? r.n : 0 };
    });
    return { mode: "combo", title: `Share of candidates choosing ${label}, ${s.year}`, format: pct,
      national: nat ? nat.pct : null, rows };
  }

  if (!data.subjectsIn(s.year).includes(s.subject)) {
    return { mode: "none", title: subjectLabel, rows: [],
      message: `${subjectLabel} was not examined in ${s.year}.` };
  }

  if (s.range) {
    const [lo, hi] = s.range;
    const share = (h) => {
      if (!h) return null;
      const total = d3.sum(h, (d) => d[1]);
      return total ? (d3.sum(h.filter((d) => d[0] >= lo - 1e-9 && d[0] <= hi + 1e-9), (d) => d[1]) / total) * 100 : null;
    };
    const rows = data.provinces.map((p) => ({
      code: p.code, name: p.name, value: share(data.hist(s.year, s.subject, p.code)),
      n: data.get(s.year, p.code, s.subject)?.n ?? 0,
    }));
    return { mode: "range", title: `Share scoring ${lo}–${hi} in ${subjectLabel}, ${s.year}`, format: pct,
      national: share(data.hist(s.year, s.subject)), rows };
  }

  const m = METRICS[s.metric];
  if (m.fromHist) {
    const natHist = data.hist(s.year, s.subject);
    const rows = data.provinces.map((p) => ({
      code: p.code, name: p.name,
      value: distributionDistance(data.hist(s.year, s.subject, p.code), natHist),
      n: data.get(s.year, p.code, s.subject)?.n ?? 0,
    }));
    return { mode: "metric", title: `${m.label}: ${subjectLabel}, ${s.year} (score points)`, format: m.format,
      diverging: false, national: null, rows };
  }
  const nat = data.get(s.year, NATIONAL, s.subject);
  const rows = data.provinces.map((p) => {
    const r = data.get(s.year, p.code, s.subject);
    return { code: p.code, name: p.name, value: r ? m.get(r, nat) : null, n: r ? r.n : 0 };
  });
  return { mode: "metric", title: `${m.label}: ${subjectLabel}, ${s.year}`, format: m.format,
    diverging: !!m.diverging, national: m.diverging ? 0 : m.get(nat, nat), rows };
}

export function comboLabel(data, combo) {
  return combo.split("+").map((k) => data.subjectLabel[k] ?? k).join(" + ");
}

export function colorScale(result) {
  const values = result.rows.map((r) => r.value).filter((v) => v != null);
  if (result.diverging) {
    const m = d3.max(values, Math.abs) || 1;
    return d3.scaleDiverging(d3.interpolateRgbBasis(DIVERGING)).domain([-m, 0, m]);
  }
  const [lo, hi] = d3.extent(values);
  return d3.scaleSequential(d3.interpolateRgbBasis(BLUE_RAMP)).domain(lo === hi ? [lo - 1, hi + 1] : [lo, hi]);
}

// Dark fills need white text; light fills need dark text.
export function textOn(fill) {
  const c = d3.lab(fill);
  return c.l < 58 ? "#ffffff" : "#191919";
}

// Wasserstein-1 distance between two score distributions given as [[score, count], ...]:
// the area between their cumulative distribution functions.
export function distributionDistance(a, b) {
  if (!a || !b) return null;
  const ta = d3.sum(a, (d) => d[1]);
  const tb = d3.sum(b, (d) => d[1]);
  if (!ta || !tb) return null;
  const pa = new Map(a.map(([s, n]) => [s, n / ta]));
  const pb = new Map(b.map(([s, n]) => [s, n / tb]));
  const grid = [...new Set([...pa.keys(), ...pb.keys()])].sort((x, y) => x - y);
  let ca = 0, cb = 0, dist = 0;
  for (let i = 0; i < grid.length - 1; i++) {
    ca += pa.get(grid[i]) ?? 0;
    cb += pb.get(grid[i]) ?? 0;
    dist += Math.abs(ca - cb) * (grid[i + 1] - grid[i]);
  }
  return dist;
}
