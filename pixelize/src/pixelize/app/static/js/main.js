import { listenToAgents, switchAgents } from './agents/page.js';
import { loadOptions } from './api.js';
import { CLEAR, rgbOf } from './colour.js';
import { listenToClaude } from './claude/link.js';
import { redo, undo } from './changes.js';
import { closeDoc, pixelizeAll, pixelizeDoc } from './documents.js';
import { byId } from './dom.js';
import { exportAll, exportDoc } from './exporting.js';
import { oncePerFrame } from './frames.js';
import { startGuest } from './guest.js';
import { buildMenus } from './menus.js';
import { drawNavigator } from './navigator.js';
import { renderPalettePanel, replaceColourEverywhere, sharePalette } from './panels/palette-panel.js';
import { renderPixelizePanel } from './panels/pixelize-panel.js';
import { renderBars, renderStatus, renderTabs } from './chrome.js';
import { paletteOf } from './pixels.js';
import { chooseFiles, listenToOpening } from './opening.js';
import { goFrame, nudgeFrame, toggleFrames, togglePlay } from './player/playback.js';
import { listenToTimeline, renderTimeline } from './player/timeline.js';
import { keepWork } from './keep/keep.js';
import { listenToPointer } from './pointer.js';
import * as partActions from './select/actions.js';
import { listenToSelectBar } from './select/bar.js';
import { listenToSheet } from './sheet.js';
import { listenToKeys } from './shortcuts.js';
import { box, draw, fittedView, fitView } from './stage.js';
import { activeDoc, onChange, state, update } from './store.js';
import { listenToTheme, switchTheme } from './theme.js';
import { showToast } from './toast.js';
import { toggleTiles } from './toggle-tiles.js';
import { moveView, stepZoom, zoomAt } from './zoom-motion.js';

const SCALES = [1, 2, 3, 4, 6, 8, 12, 16];
const failed = (message) => showToast(message, 'error');

function zoomBy(direction) {
  const { width, height } = box();
  zoomAt(direction, { x: width / 2, y: height / 2 });
}

const actions = {
  ...partActions,
  open: () => chooseFiles(false),
  openAsItIs: () => chooseFiles(true),
  pixelize: () => activeDoc() && !state.busy && pixelizeDoc(activeDoc()).catch((error) => failed(error.message)),
  pixelizeAll: () => !state.busy && pixelizeAll(failed),
  undo,
  redo,
  export: () => activeDoc()?.pixels && exportDoc(activeDoc(), state.exportScale),
  exportAll: () => exportAll(state.docs, state.exportScale),
  tool: (tool) => update({ tool }),
  mode: (mode) => update({ mode }),
  toggleGrid: () => update({ grid: !state.grid }),
  toggleFrames,
  toggleTiles,
  togglePlay,
  nudgeFrame,
  previousFrame: () => goFrame(-1),
  nextFrame: () => goFrame(1),
  toggleOnion: () => update({ onion: !state.onion }),
  swapColours: () => update({ colour: state.second, second: state.colour }),
  resetColours: () => update({ colour: [0, 0, 0, 255], second: CLEAR }),
  close: () => activeDoc() && closeDoc(activeDoc().id),
  replaceColour: replaceColourEverywhere,
  sharePalette,
  switchTheme,
  switchAgents,
  zoomIn: () => zoomBy('in'),
  zoomOut: () => zoomBy('out'),
  fit: () => activeDoc()?.view && moveView(activeDoc(), fittedView(activeDoc())),
};

function listenToButtons() {
  const clicks = { 'open-big': actions.open, grid: actions.toggleGrid, tiles: actions.toggleTiles, 'zoom-in': actions.zoomIn, 'zoom-out': actions.zoomOut, 'zoom-fit': actions.fit, 'colour-swap': actions.swapColours, export: actions.export, undo, redo };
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

// The panels are built again only when what they show changes, so a menu keeps its focus while the
// pointer moves over the canvas.
const shown = new Map();
function renderWhenChanged(name, signature, render) {
  if (shown.get(name) !== signature) {
    shown.set(name, signature);
    render();
  }
}

const paint = oncePerFrame((now) => {
  stepZoom(now);
  draw();
  drawNavigator();
});

function render() {
  const doc = activeDoc();
  // The tabs and the player take room from the canvas, so they show before a picture is fitted to it.
  renderTabs();
  renderTimeline();
  if (doc?.pixels && !doc.view) {
    fitView(doc);
  }

  if (doc?.pixels) {
    doc.palette ??= paletteOf(doc.pixels);
  }

  const docKey = `${state.activeId}:${doc?.version}:${state.docs.length}:${state.busy}`;
  renderBars();
  renderStatus();
  renderWhenChanged('pixelize', `${docKey}:${JSON.stringify(state.settings)}:${Boolean(state.options)}`, () => renderPixelizePanel(actions));
  renderWhenChanged('palette', `${docKey}:${state.colour}`, renderPalettePanel);
  paint();
}

function takeOptions(options) {
  update({ options });
  startGuest(options, failed);
}

onChange(render);
buildMenus(actions);
listenToTheme();
listenToButtons();
listenToSelectBar();
listenToTimeline(actions);
listenToOpening(failed);
listenToPointer();
listenToKeys(actions);
listenToSheet();
new ResizeObserver(() => requestAnimationFrame(draw)).observe(byId('stage'));
loadOptions().then(takeOptions, (error) => failed(`The options did not load: ${error.message}`));
render();

// Claude and the agents find the pictures by their numbers, so the kept ones come back first.
keepWork(failed).then(() => {
  listenToClaude();
  listenToAgents();
});
