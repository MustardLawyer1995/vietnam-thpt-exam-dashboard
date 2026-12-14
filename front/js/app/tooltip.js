// Shared tooltip (one element, #tooltip) and small HTML helpers.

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
