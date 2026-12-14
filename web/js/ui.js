// Small shared UI helpers: tooltip, table views, legends, colours.
import * as d3 from "https://cdn.jsdelivr.net/npm/d3@7/+esm";

export const YEAR_COLOR = { 2024: "#00b894", 2025: "#f47230", 2026: "#257de0" };
export const yearColor = (y) => YEAR_COLOR[y] ?? "#666666";

const tip = document.getElementById("tooltip");

export function showTooltip(event, html) {
  tip.innerHTML = html;
  tip.hidden = false;
  const pad = 14;
  const { innerWidth: w, innerHeight: h } = window;
  const rect = tip.getBoundingClientRect();
  let x = event.clientX + pad;
  let y = event.clientY + pad;
  if (x + rect.width > w - 8) x = event.clientX - rect.width - pad;
  if (y + rect.height > h - 8) y = event.clientY - rect.height - pad;
  tip.style.left = `${Math.max(8, x)}px`;
  tip.style.top = `${Math.max(8, y)}px`;
}

// Keyboard focus shows the same tooltip as hover, anchored to the element.
export function showTooltipAt(element, html) {
  const r = element.getBoundingClientRect();
  showTooltip({ clientX: r.right, clientY: r.top }, html);
}

export function hideTooltip() {
  tip.hidden = true;
}

export function ttRow(key, value, color) {
  const sw = color ? `<span class="swatch" style="background:${color}"></span>` : "";
  return `<div class="tt-row"><span class="tt-key">${sw}${key}</span><span>${value}</span></div>`;
}

export function escapeHtml(s) {
  return String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
}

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
