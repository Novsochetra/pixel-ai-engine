import { startCharacters } from './characters/page.js';
import { startStudio } from './studio/panel.js';
import { listenToAgents, switchAgents } from './agents/page.js';
import { listenToArts, renderArts } from './agents/strip.js';
import { goArt } from './agents/switch.js';
import { loadOptions } from './api.js';
import { askForBlank } from './blank.js';
import { listenToButtons } from './buttons.js';
import { CLEAR } from './colour.js';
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
import { addFrameAfter, goFrame, nudgeFrame, toggleFrames, togglePlay } from './player/playback.js';
import { listenToTimeline, renderTimeline } from './player/timeline.js';
import { keepWork } from './keep/keep.js';
import { listenToPages, switchPage } from './pages.js';
import { listenToPointer } from './pointer.js';
import * as partActions from './select/actions.js';
import { listenToScenes } from './scenes/page.js';
import { listenToSelectBar } from './select/bar.js';
import { listenToSheet } from './sheet.js';
import { listenToKeys } from './shortcuts.js';
import { box, draw, fittedView, fitView } from './stage.js';
import { activeDoc, onChange, state, update } from './store.js';
import { listenToTheme, switchTheme } from './theme.js';
import { listenToTiles } from './tiles/page.js';
import { startTips } from './tips.js';
import { showToast } from './toast.js';
import { toggleTiles } from './toggle-tiles.js';
import { startWorkBar } from './work/bar.js';
import { showOriginal, toggleBefore } from './work/compare.js';
import { renderWhenChanged } from './when-changed.js';
import { moveView, stepZoom, zoomAt } from './zoom-motion.js';

const failed = (message) => showToast(message, 'error');

function zoomBy(direction) {
  const { width, height } = box();
  zoomAt(direction, { x: width / 2, y: height / 2 });
}

const actions = {
  ...partActions,
  newPicture: () => askForBlank(failed),
  open: () => chooseFiles(false),
  openAsItIs: () => chooseFiles(true),
  pixelize: () => activeDoc() && !activeDoc().ofSet && !state.busy && pixelizeDoc(activeDoc()).catch((error) => failed(error.message)),
  pixelizeAll: () => !state.busy && pixelizeAll(failed),
  undo,
  redo,
  export: () => activeDoc()?.pixels && exportDoc(activeDoc(), state.exportScale),
  exportAll: () => exportAll(state.docs, state.exportScale),
  tool: (tool) => update({ tool }),
  mode: showOriginal,
  toggleBefore,
  toggleGrid: () => update({ grid: !state.grid }),
  toggleFrames,
  toggleTiles,
  togglePlay,
  nudgeFrame,
  addFrame: addFrameAfter,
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
  previousArt: () => goArt(-1),
  nextArt: () => goArt(1),
  switchTilesPage: () => switchPage('tiles'),
  switchScenesPage: () => switchPage('scenes'),
  zoomIn: () => zoomBy('in'),
  zoomOut: () => zoomBy('out'),
  fit: () => activeDoc()?.view && moveView(activeDoc(), fittedView(activeDoc())),
};

const paint = oncePerFrame((now) => {
  stepZoom(now);
  draw();
  drawNavigator();
});

function render() {
  const doc = activeDoc();
  // The tabs, the agent's pictures and the player take room from the canvas, so they show before a picture is fitted to it.
  renderTabs();
  renderArts();
  renderTimeline();
  if (doc?.pixels && !doc.view) {
    fitView(doc);
  }

  if (doc?.pixels) {
    doc.palette ??= doc.ofSet?.colours ?? paletteOf(doc.pixels);
  }

  const docKey = `${state.activeId}:${doc?.version}:${state.docs.length}:${state.busy}`;
  renderBars();
  renderStatus();
  // The panels are built again only when what they show changes, so a menu keeps its focus while the
  // pointer moves over the canvas.
  renderWhenChanged('pixelize', `${docKey}:${JSON.stringify([state.settings, state.options?.palettes])}`, () => renderPixelizePanel(actions));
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
listenToButtons(actions);
startStudio();
startCharacters();
startWorkBar();
listenToSelectBar();
listenToArts();
listenToTimeline(actions);
listenToOpening(failed);
listenToPointer();
listenToKeys(actions);
listenToSheet();
startTips();
listenToPages();
listenToTiles();
listenToScenes();
new ResizeObserver(() => requestAnimationFrame(draw)).observe(byId('stage'));
loadOptions().then(takeOptions, (error) => failed(`The options did not load: ${error.message}`));
render();

// Claude and the agents find the pictures by their numbers, so the kept ones come back first.
keepWork(failed).then(() => {
  listenToClaude();
  listenToAgents();
});
