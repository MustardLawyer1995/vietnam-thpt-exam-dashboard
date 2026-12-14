// Shared application state with a tiny publish/subscribe mechanism.
// Every view reads from `state` and re-renders when it changes; the state is
// mirrored in the URL so any view of the dashboard can be shared as a link.

export const DEFAULTS = Object.freeze({
  year: 2026,
  subject: "math",
  metric: "mean",
  province: null,   // 34-province code, or null for the whole country
  range: null,      // [low, high] score range brushed on the histogram
  combo: null,      // elective combination key, e.g. "physics+chemistry"
  story: null,      // id of the active key-finding card
});

export const state = { ...DEFAULTS };

const listeners = new Set();
const hoverListeners = new Set();
let hovered = null;

export function subscribe(fn) {
  listeners.add(fn);
}

export function setState(patch) {
  const changed = Object.keys(patch).filter((k) => !sameValue(state[k], patch[k]));
  if (!changed.length) return;
  Object.assign(state, patch);
  if (!("story" in patch)) state.story = null; // manual changes leave the guided finding
  writeUrl();
  listeners.forEach((fn) => fn(state, changed));
}

export function resetState() {
  setState({ ...DEFAULTS });
}

// Hover is transient (not stored in the URL); it links the map and the ranking.
export function onHover(fn) {
  hoverListeners.add(fn);
}

export function setHover(code) {
  if (hovered === code) return;
  hovered = code;
  hoverListeners.forEach((fn) => fn(code));
}

function sameValue(a, b) {
  return JSON.stringify(a) === JSON.stringify(b);
}

function writeUrl() {
  const p = new URLSearchParams();
  if (state.year !== DEFAULTS.year) p.set("year", state.year);
  if (state.subject !== DEFAULTS.subject) p.set("subject", state.subject);
  if (state.metric !== DEFAULTS.metric) p.set("measure", state.metric);
  if (state.province != null) p.set("province", state.province);
  if (state.range) p.set("range", state.range.join("-"));
  if (state.combo) p.set("combo", state.combo);
  const query = p.toString();
  history.replaceState(null, "", query ? `?${query}` : location.pathname);
}

// Read the URL once at start-up; invalid values fall back to the defaults.
export function readUrl({ years, subjects, metrics, provinces, combos }) {
  const p = new URLSearchParams(location.search);
  const patch = {};
  const year = Number(p.get("year"));
  if (years.includes(year)) patch.year = year;
  if (subjects.includes(p.get("subject"))) patch.subject = p.get("subject");
  if (metrics.includes(p.get("measure"))) patch.metric = p.get("measure");
  const province = Number(p.get("province"));
  if (p.has("province") && provinces.includes(province)) patch.province = province;
  const range = (p.get("range") || "").split("-").map(Number);
  if (range.length === 2 && range.every((v) => v >= 0 && v <= 10) && range[0] < range[1]) {
    patch.range = range;
  }
  if (combos.includes(p.get("combo"))) patch.combo = p.get("combo");
  Object.assign(state, patch);
}
