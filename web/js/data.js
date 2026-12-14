// Loads the aggregated JSON produced by build_data.py and offers lookups.
import * as d3 from "https://cdn.jsdelivr.net/npm/d3@7/+esm";

export const NATIONAL = "VN";
export const UNKNOWN = -1;

export async function loadData(base = "data") {
  const [summary, choices, meta, analysis, correlations] = await Promise.all([
    d3.json(`${base}/summary.json`),
    d3.json(`${base}/choices.json`),
    d3.json(`${base}/meta.json`),
    // Optional: written by analysis.py. The dashboard works without it.
    d3.json(`${base}/analysis.json`).catch(() => null),
    // Optional: written by correlations.py.
    d3.json(`${base}/correlations.json`).catch(() => null),
  ]);
  const years = Object.keys(meta.years).map(Number).sort((a, b) => a - b);
  const hists = Object.fromEntries(
    await Promise.all(years.map(async (y) => [y, await d3.json(`${base}/hist/${y}.json`)])),
  );

  const index = new Map(summary.map((r) => [`${r.year}|${r.level}|${r.code}|${r.key}`, r]));
  const choiceIndex = new Map(
    choices.map((r) => [`${r.year}|${r.level}|${r.code}|${r.combo}|${r.n_electives}`, r]),
  );
  const provinces = Object.entries(meta.provinces34)
    .map(([code, name]) => ({ code: Number(code), name }))
    .sort((a, b) => a.name.localeCompare(b.name, "vi"));
  const provinceName = new Map(provinces.map((p) => [p.code, p.name]));
  const choiceYears = [...new Set(choices.map((r) => r.year))].sort((a, b) => a - b);

  return {
    meta,
    analysis,
    correlations,
    years,
    hists,
    choices,
    choiceYears,
    provinces,
    subjectLabel: meta.subjects,
    // All subjects that appear in any year, in the order of meta.subjects.
    subjects: Object.keys(meta.subjects).filter((k) => years.some((y) => meta.years[y].subjects.includes(k))),
    subjectsIn: (year) => meta.years[year].subjects,
    candidates: (year) => meta.years[year].rows,
    curriculum: (year) => meta.years[year].curriculum,
    provinceName: (code) => (code === NATIONAL ? "Vietnam" : provinceName.get(code) ?? "Unknown province"),
    // One summary row: level "VN" (code "VN") or "P34" (numeric code).
    get(year, code, key) {
      const level = code === NATIONAL ? "VN" : "P34";
      return index.get(`${year}|${level}|${code}|${key}`);
    },
    // Score distribution as [[score, candidates], ...] for the country or one province.
    hist(year, key, code = NATIONAL) {
      const bySubject = hists[year]?.subjects?.[key];
      if (!bySubject) return null;
      return code === NATIONAL ? bySubject[NATIONAL] : bySubject[`P34:${code}`] ?? null;
    },
    choice(year, code, combo) {
      const level = code === NATIONAL ? "VN" : "P34";
      return choiceIndex.get(`${year}|${level}|${code}|${combo}|2`);
    },
    // Two-elective combinations for one place and year.
    combosFor(year, code = NATIONAL) {
      const level = code === NATIONAL ? "VN" : "P34";
      return choices.filter((r) => r.year === year && r.level === level && r.code === code && r.n_electives === 2);
    },
  };
}
