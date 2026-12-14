// Project and team information shown in the page header and footer.
// This is the only place to edit: fill in the empty fields and the member list, and the page
// shows them. Empty fields and an empty member list are hidden, so no blank appears on the page.
export const PROJECT = {
  title: "Vietnam THPT Exam Score Dashboard, 2024–2026",
  tagline: "How Vietnam's national high-school graduation exam changed with the 2018 curriculum: " +
    "score distributions, elective choices and provincial differences for about 3.4 million candidates.",
  course: "Data Science and Data Visualization (IT138IU)",
  kind: "Final Project",
  university: "International University – VNU-HCM",
  school: "School of Computer Science and Engineering",
  group: "",      // e.g. "Group 5"
  term: "",       // e.g. "Semester 1, 2026–2027"
  lecturer: "",   // e.g. "Dr. Nguyen Van A"
  // The author: { name: "Nguyen Van A", id: "ITITIU21001" }. Leave id empty to show the name only.
  // (A list, so that more members could be added; one entry is shown as "Author".)
  members: [{ name: "Trần Minh Quang", id: "ITITIU19192" }],
};

const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

export function renderProject(p = PROJECT) {
  document.title = p.title;
  const set = (id, text) => {
    const el = document.getElementById(id);
    if (!el) return;
    el.textContent = text;
    el.hidden = !text;
  };
  set("project-title", p.title);
  set("project-tagline", p.tagline);
  set("project-course", [p.course, p.kind, p.group, p.term].filter(Boolean).join(" · "));
  set("project-school", [p.university, p.school].filter(Boolean).join(" · "));

  const team = document.getElementById("project-team");
  if (team) {
    const people = p.members.filter((m) => m && m.name)
      .map((m) => `<span class="member">${esc(m.name)}${m.id ? ` <span class="member-id">(${esc(m.id)})</span>` : ""}</span>`);
    const parts = [];
    const label = people.length === 1 ? "Author" : "Team";
    if (people.length) parts.push(`<span class="meta-label">${label}</span> ${people.join('<span class="sep"> · </span>')}`);
    if (p.lecturer) parts.push(`<span class="meta-label">Lecturer</span> ${esc(p.lecturer)}`);
    team.innerHTML = parts.map((x) => `<span class="meta-item">${x}</span>`).join("");
    team.hidden = !parts.length;
  }
  const foot = document.getElementById("footer-project");
  if (foot) {
    const who = [p.title, p.course, p.group].filter(Boolean).join(" · ");
    const names = p.members.filter((m) => m && m.name).map((m) => m.name).join(", ");
    foot.textContent = names ? `${who}. Prepared by ${names}.` : `${who}.`;
  }
}
