// "Table" buttons: show or hide the table view under each figure.
import * as d3 from "https://cdn.jsdelivr.net/npm/d3@7/+esm";

export function initTableToggles() {
  d3.selectAll(".table-toggle").on("click", function () {
    const table = document.getElementById(`${this.dataset.view}-table`);
    table.hidden = !table.hidden;
    this.textContent = table.hidden ? "Table" : "Chart only";
    this.setAttribute("aria-expanded", String(!table.hidden));
  });
}