import { rgbOf } from './colour.js';
import { byId } from './dom.js';
import { state, update } from './store.js';

const SCALES = [1, 2, 3, 4, 6, 8, 12, 16];

export function listenToButtons(actions) {
  const clicks = { 'open-big': actions.open, 'new-big': actions.newPicture, grid: actions.toggleGrid, tiles: actions.toggleTiles, 'zoom-in': actions.zoomIn, 'zoom-out': actions.zoomOut, 'zoom-fit': actions.fit, 'colour-swap': actions.swapColours, export: actions.export, undo: actions.undo, redo: actions.redo };
  for (const [id, action] of Object.entries(clicks)) {
    byId(id).addEventListener('click', action);
  }

  document.querySelectorAll('[data-mode]').forEach((button) => button.addEventListener('click', () => actions.mode(button.dataset.mode)));
  document.querySelectorAll('[data-tool]').forEach((button) => button.addEventListener('click', () => actions.tool(button.dataset.tool)));
  byId('colour').addEventListener('input', (event) => update({ colour: rgbOf(event.target.value) }));
  byId('colour-second').addEventListener('input', (event) => update({ second: rgbOf(event.target.value) }));
  const scale = byId('export-scale');
  scale.append(...SCALES.map((value) => new Option(`${value}×`, String(value))));
  scale.value = String(state.exportScale);
  scale.addEventListener('change', () => update({ exportScale: Number(scale.value) }));
}
