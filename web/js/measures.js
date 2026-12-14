// What the map and the ranking show for each province. Both views call
// provinceValues(), so they always agree. Priority: a selected elective
// combination, then a brushed score range, then the chosen measure.
import * as d3 from "https://cdn.jsdelivr.net/npm/d3@7/+esm";
import { NATIONAL } from "./data.js";

export const METRICS = {
  mean: { label: "Mean score", short: "Mean", format: d3.format(".2f"), get: (r) => r.mean },
  median: { label: "Median score", short: "Median", format: d3.format(".2f"), get: (r) => r.median },
  gap: {
    label: "Difference from the national mean",
    short: "Gap to national mean",
    format: d3.format("+.2f"),
    diverging: true,
    get: (r, nat) => r.mean - nat.mean,
  },
  pct_ge8: { label: "Share scoring 8 or more", short: "% ≥ 8", format: pct, get: (r) => r.pct_ge8 },
  pct_lt5: { label: "Share scoring below 5", short: "% < 5", format: pct, get: (r) => r.pct_lt5 },
  pct_le1: {
    label: "Share at or below the failing floor (1 point)",
    short: "% ≤ 1",
    format: pct,
    get: (r) => r.pct_le1,
  },
  // Idea adapted from a Kaggle notebook that spotted an unusual spike in one province's
  // Mathematics scores (Ha Giang, 2018): how far is each province's whole score
  // distribution from the national one? Wasserstein-1 distance, in score points.
  shape: {
    label: "Unusual distribution (distance from the national one)",
    short: "Distance",
    format: d3.format(".2f"),
    fromHist: true,
  },
  n: { label: "Candidates who sat the subject", short: "Candidates", format: d3.format(","), get: (r) => r.n },
};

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

function pct(v) {
  return `${d3.format(".1f")(v)}%`;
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

// Sequential blue ramp (light -> dark) and a blue/red diverging ramp with a grey midpoint.
const BLUE_RAMP = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"];
const DIVERGING = ["#a32b2c", "#ec4647", "#f6b9b9", "#efefef", "#b6d5f8", "#2370cd", "#0e3d7e"];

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
