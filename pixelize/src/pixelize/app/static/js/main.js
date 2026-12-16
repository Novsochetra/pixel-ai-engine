import { loadOptions } from './api.js';
import { rgbOf } from './colour.js';
import { closeDoc, openFiles, pixelizeAll, pixelizeDoc, redo, undo } from './documents.js';
import { byId } from './dom.js';
import { exportAll, exportDoc } from './exporting.js';
import { buildMenus } from './menus.js';
import { drawNavigator } from './navigator.js';
import { renderPalettePanel, replaceColourEverywhere, sharePalette } from './panels/palette-panel.js';
import { renderPixelizePanel } from './panels/pixelize-panel.js';
import { renderBars, renderStatus, renderTabs } from './chrome.js';
import { paletteOf } from './pixels.js';
import { listenToPointer } from './pointer.js';
import { listenToKeys } from './shortcuts.js';
import { box, draw, fitView } from './stage.js';
import { activeDoc, changed, onChange, state, update } from './store.js';
import { showToast } from './toast.js';
import { zoomAround, zoomIn, zoomOut } from './view.js';

const SCALES = [1, 2, 3, 4, 6, 8, 12, 16];
const failed = (message) => showToast(message, 'error');

function zoomBy(step) {
  const doc = activeDoc();
  if (doc?.view) {
    const { width, height } = box();
    doc.view = zoomAround(doc.view, step(doc.view.zoom), width / 2, height / 2);
    changed();
  }
}

const actions = {
  open: () => byId('file').click(),
  pixelize: () => activeDoc() && !state.busy && pixelizeDoc(activeDoc()).catch((error) => failed(error.message)),
  pixelizeAll: () => !state.busy && pixelizeAll(failed),
  undo,
  redo,
  export: () => activeDoc()?.pixels && exportDoc(activeDoc(), state.exportScale),
  exportAll: () => exportAll(state.docs, state.exportScale),
  tool: (tool) => update({ tool }),
  mode: (mode) => update({ mode }),
  toggleGrid: () => update({ grid: !state.grid }),
  close: () => activeDoc() && closeDoc(activeDoc().id),
  replaceColour: replaceColourEverywhere,
  sharePalette,
  zoomIn: () => zoomBy(zoomIn),
  zoomOut: () => zoomBy(zoomOut),
  fit: () => activeDoc()?.pixels && (fitView(activeDoc()), changed()),
};

function listenToDrops() {
  const stage = byId('stage');
  const open = (files) => openFiles([...files].filter((file) => file.type.startsWith('image/')), failed);
  byId('file').addEventListener('change', (event) => open(event.target.files).then(() => (event.target.value = '')));
  stage.addEventListener('dragover', (event) => {
    event.preventDefault();
    stage.dataset.dragging = 'true';
  });
  stage.addEventListener('dragleave', () => (stage.dataset.dragging = 'false'));
  stage.addEventListener('drop', (event) => {
    event.preventDefault();
    stage.dataset.dragging = 'false';
    open(event.dataTransfer.files);
  });
}

function listenToButtons() {
  const clicks = { 'open-big': actions.open, grid: actions.toggleGrid, 'zoom-in': actions.zoomIn, 'zoom-out': actions.zoomOut, 'zoom-fit': actions.fit, export: actions.export, undo, redo };
  for (const [id, action] of Object.entries(clicks)) {
    byId(id).addEventListener('click', action);
  }

  document.querySelectorAll('[data-mode]').forEach((button) => button.addEventListener('click', () => actions.mode(button.dataset.mode)));
  document.querySelectorAll('[data-tool]').forEach((button) => button.addEventListener('click', () => actions.tool(button.dataset.tool)));
  byId('colour').addEventListener('input', (event) => update({ colour: rgbOf(event.target.value) }));
  const scale = byId('export-scale');
  scale.append(...SCALES.map((value) => new Option(`${value}×`, String(value))));
  scale.value = String(state.exportScale);
  scale.addEventListener('change', () => update({ exportScale: Number(scale.value) }));
}

// The panels are built again only when what they show changes, so a menu keeps its focus while the
// pointer moves over the canvas.
const shown = new Map();
function renderWhenChanged(name, signature, render) {
  if (shown.get(name) !== signature) {
    shown.set(name, signature);
    render();
  }
}

let frame = 0;
function render() {
  const doc = activeDoc();
  if (doc?.pixels && !doc.view) {
    fitView(doc);
  }

  if (doc?.pixels) {
    doc.palette ??= paletteOf(doc.pixels);
  }

  const docKey = `${state.activeId}:${doc?.version}:${state.docs.length}:${state.busy}`;
  renderTabs();
  renderBars();
  renderStatus();
  renderWhenChanged('pixelize', `${docKey}:${JSON.stringify(state.settings)}:${Boolean(state.options)}`, () => renderPixelizePanel(actions));
  renderWhenChanged('palette', `${docKey}:${state.colour}`, renderPalettePanel);
  cancelAnimationFrame(frame);
  frame = requestAnimationFrame(() => {
    draw();
    drawNavigator();
  });
}

// While the look is being chosen, ?look=swiss (or swiss-light) tries it.
const look = new URLSearchParams(location.search).get('look');
if (look) {
  byId('look').href = `css/looks/${look}.css`;
}

onChange(render);
buildMenus(actions);
listenToButtons();
listenToDrops();
listenToPointer();
listenToKeys(actions);
new ResizeObserver(() => requestAnimationFrame(draw)).observe(byId('stage'));
loadOptions().then((options) => update({ options }), (error) => failed(`The options did not load: ${error.message}`));
render();
