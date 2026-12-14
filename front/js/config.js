// Constants: where the data lives, labels, the measures the map can show, and colours.
import * as d3 from "https://cdn.jsdelivr.net/npm/d3@7/+esm";

export const DATA_DIR = "data/dashboard";
export const ASSETS_DIR = "front/assets";
export const NATIONAL = "VN";
export const UNKNOWN = -1;

// Year colours (validated categorical palette, light mode).
export const YEAR_COLOR = { 2024: "#00b894", 2025: "#f47230", 2026: "#257de0" };
export const yearColor = (y) => YEAR_COLOR[y] ?? "#666666";

// Sequential blue ramp (light -> dark) and a blue/red diverging ramp with a grey midpoint.
export const BLUE_RAMP = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"];
export const DIVERGING = ["#a32b2c", "#ec4647", "#f6b9b9", "#efefef", "#b6d5f8", "#2370cd", "#0e3d7e"];

export function pct(v) {
  return `${d3.format(".1f")(v)}%`;
}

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
