import { followServer } from '../agents/feed.js';
import { addTileCommands } from '../claude/tiles.js';
import { byId } from '../dom.js';
import { pageAt, turnOffPage } from '../pages.js';
import { onChange, state } from '../store.js';
import { listenToBar, renderBar } from './bar.js';
import { listenToGestures } from './gestures.js';
import { listenToTileKeys } from './keys.js';
import { chosenSet, model, onTilesChange, tilesChanged } from './model.js';
import { openNewSet } from './new-set.js';
import { renderPanel } from './panel.js';
import { followTiles, isPolishing } from './polish.js';
import { startPolishBar } from './polish-bar.js';
import { drawStage, renderStage } from './stage.js';
import { listenToTools, renderTools } from './tools.js';

const TICK = 5000;

function render() {
  const making = model.sets.filter((set) => set.state === 'making').length;
  byId('tiles-count').textContent = making ? String(making) : '';
  if (state.page !== 'tiles') {
    return;
  }

  const isEmpty = model.sets.length === 0;
  byId('tiles-empty').hidden = !isEmpty;
  byId('tiles-work').hidden = isEmpty;
  if (isEmpty) {
    return;
  }

  renderBar();
  renderTools();
  renderPanel();
  renderStage();
}

function take({ sets }) {
  const newest = sets.at(-1)?.number;
  const isNew = model.sets.length > 0 && newest > (model.sets.at(-1)?.number ?? 0);
  Object.assign(model, { sets, isLoaded: true });
  // A new set begins: the page goes to it, as the user wants to see it being made.
  tilesChanged(isNew && !model.draft ? { chosen: newest, step: null, view: null, spot: '' } : {});
}

function openAddressed() {
  const { page, part } = pageAt(location.hash);
  if (page === 'tiles' && part && Number(part) !== chosenSet()?.number) {
    tilesChanged({ chosen: Number(part), step: null, view: null, spot: '' });
  }
}

let shownPage = '';
function renderOnOpen({ page }) {
  if (shownPage !== page) {
    shownPage = page;
    render();
  }
}

export function listenToTiles() {
  onTilesChange(render);
  followTiles();
  addTileCommands();
  startPolishBar();
  onChange(renderOnOpen);
  byId('tiles-new').addEventListener('click', openNewSet);
  listenToBar();
  listenToTileKeys();
  listenToTools();
  listenToGestures();
  window.addEventListener('hashchange', openAddressed);
  openAddressed();
  render();
  new ResizeObserver(drawStage).observe(byId('tiles-canvas'));
  followServer('/api/tiles', { onNews: take, onOff: () => turnOffPage('tiles'), isLive: () => state.page === 'tiles' || isPolishing() });
  setInterval(render, TICK);
}
