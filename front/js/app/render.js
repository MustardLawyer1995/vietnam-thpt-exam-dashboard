// Draw every view once, then again whenever the shared state changes.
import { subscribe } from "../state.js";

export function startRendering(views) {
  const renderAll = () => views.forEach((render) => render());
  subscribe(renderAll);
  renderAll();
}