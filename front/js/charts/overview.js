// Key findings (the narrow "stem" of a martini-glass layout). Every figure is
// computed from the data at load time; selecting a card sets up the views.
import * as d3 from "https://cdn.jsdelivr.net/npm/d3@7/+esm";
import { state, setState } from "../state.js";
import { NATIONAL } from "./shared.js";
import { comboLabel } from "./shared.js";

const f2 = d3.format(".2f");
const num = d3.format(",");
const pct = (v) => `${d3.format(".1f")(v)}%`;

export function buildFindings(data) {
  const [first, second] = data.years;
  const latest = data.years[data.years.length - 1];
  const common = data.subjectsIn(first).filter((k) => data.subjectsIn(second).includes(k));
  const findings = [];

  // 1. The largest fall in the national mean between the old and the new curriculum.
  const meanChange = common.map((key) => ({
    key, a: data.get(first, NATIONAL, key).mean, b: data.get(second, NATIONAL, key).mean,
    c: data.get(latest, NATIONAL, key)?.mean,
  })).sort((p, q) => (p.b - p.a) - (q.b - q.a))[0];
  if (meanChange) {
    const label = data.subjectLabel[meanChange.key];
    findings.push({
      id: "mean-drop", question: "Q1",
      kicker: "Largest fall in a mean score",
      figure: `${f2(meanChange.a)} → ${f2(meanChange.b)}`,
      text: `${label}: the national mean fell from ${f2(meanChange.a)} in ${first} to ${f2(meanChange.b)} in ${second}, ` +
        `the first exam under the new curriculum` +
        (meanChange.c != null && latest !== second ? `, and was ${f2(meanChange.c)} in ${latest}.` : "."),
      patch: { subject: meanChange.key, metric: "mean", year: second, province: null, range: null, combo: null },
    });
  }

  // 2. The largest relative fall in the number of candidates sitting a subject.
  const turnout = common.map((key) => ({
    key, a: data.get(first, NATIONAL, key).n, b: data.get(second, NATIONAL, key).n,
  })).sort((p, q) => p.b / p.a - q.b / q.a)[0];
  if (turnout) {
    const label = data.subjectLabel[turnout.key];
    findings.push({
      id: "turnout", question: "Q2",
      kicker: "Largest fall in candidates",
      figure: d3.format("+.0%")(turnout.b / turnout.a - 1),
      text: `${num(turnout.a)} candidates sat ${label} in ${first}, but only ${num(turnout.b)} in ${second}, ` +
        `once students chose two electives under the new curriculum.`,
      patch: { subject: turnout.key, metric: "n", year: second, province: null, range: null, combo: null },
    });
  }

  // 3. The most common pair of electives.
  if (data.choiceYears.length) {
    const cy = data.choiceYears[data.choiceYears.length - 1];
    const top = d3.greatest(data.combosFor(cy), (r) => r.pct);
    const prevYear = data.choiceYears.length > 1 ? data.choiceYears[0] : null;
    const prev = prevYear ? data.choice(prevYear, NATIONAL, top.combo) : null;
    findings.push({
      id: "combo", question: "Q2",
      kicker: `Most common electives, ${cy}`,
      figure: pct(top.pct),
      text: `${comboLabel(data, top.combo)} was the most common pair of electives in ${cy}` +
        (prev ? ` (${pct(prev.pct)} in ${prevYear}).` : ".") + " Select to see how this varies by province.",
      patch: { combo: top.combo, year: cy, province: null, range: null },
    });
  }

  // 4. The provincial gap in Mathematics in the latest year.
  const means = data.provinces.map((p) => ({ ...p, mean: data.get(latest, p.code, "math")?.mean }))
    .filter((p) => p.mean != null);
  if (means.length) {
    const hi = d3.greatest(means, (p) => p.mean);
    const lo = d3.least(means, (p) => p.mean);
    findings.push({
      id: "gap", question: "Q3",
      kicker: `Provincial gap in Mathematics, ${latest}`,
      figure: `${f2(hi.mean - lo.mean)} points`,
      text: `The mean Mathematics score ranged from ${f2(lo.mean)} in ${lo.name} to ${f2(hi.mean)} in ${hi.name}.`,
      patch: { subject: "math", metric: "gap", year: latest, province: null, range: null, combo: null },
    });
  }
  return findings;
}

export function createStory(data) {
  const findings = buildFindings(data);
  const cards = d3.select("#story-cards").selectAll("button").data(findings).join("button")
    .attr("type", "button").attr("class", "story-card")
    .on("click", (e, d) => setState({ ...d.patch, story: state.story === d.id ? null : d.id }));
  const kicker = cards.append("span").attr("class", "story-kicker");
  kicker.append("span").attr("class", "q-tag").text((d) => d.question);
  kicker.append("span").text((d) => d.kicker);
  cards.append("span").attr("class", "story-figure").text((d) => d.figure);
  cards.append("span").attr("class", "story-text").text((d) => d.text);

  return function render() {
    cards.classed("active", (d) => d.id === state.story).attr("aria-pressed", (d) => d.id === state.story);
  };
}
