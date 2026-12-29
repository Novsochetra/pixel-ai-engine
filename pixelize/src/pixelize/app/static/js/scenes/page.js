import { followServer } from '../agents/feed.js';
import { byId } from '../dom.js';
import { pageAt, turnOffPage } from '../pages.js';
import { onChange, state } from '../store.js';
import { showToast } from '../toast.js';
import { listenToAdding } from './adding.js';
import { buildBar, renderBar } from './bar.js';
import { followScenePictures, isEditingScene } from './editing.js';
import { listenToGestures } from './gestures.js';
import { forgetUnused } from './images.js';
import { renderInspector } from './inspector.js';
import { listenToSceneKeys } from './keys.js';
import { buildLayers, renderLayers, showChosenRow } from './layer-list.js';
import { model, onScenesChange, scenesChanged } from './model.js';
import { buildNotes, placeDraft, renderNotes } from './notes.js';
import { listenToNudges } from './nudge.js';
import { loadScene } from './requests.js';
import { listenToScroll, renderScroll } from './scroll-view.js';
import { openNewScene, showScene } from './settings.js';
import { drawStage } from './stage.js';

const KEPT = 'pixelize-scene';

const isOpen = () => state.page === 'scenes';

function renderSide() {
  byId('scenes-side').hidden = !model.isSideShown;
  byId('scenes-layers-side').hidden = model.side !== 'layers';
  byId('scenes-notes-side').hidden = model.side !== 'notes';
  if (model.isSideShown) {
    renderLayers();
    renderInspector();
    renderNotes();
  }
}

let shownSelection = null;
let shownScene = null;

function renderScene() {
  renderBar();
  byId('scenes-canvas').dataset.tool = model.tool;
  if (!model.scene) {
    return;
  }

  renderSide();
  placeDraft();
  renderScroll();
  drawStage();
  if (shownSelection !== model.selected) {
    shownSelection = model.selected;
    showChosenRow();
  }

  if (shownScene !== model.scene) {
    shownScene = model.scene;
    forgetUnused(model.scene);
  }
}

function render() {
  if (!isOpen()) {
    return;
  }

  const isEmpty = model.isLoaded && model.list.length === 0;
  byId('scenes-empty').hidden = !isEmpty;
  byId('scenes-work').hidden = isEmpty;
  if (!isEmpty) {
    renderScene();
  }
}

// The one asked for by the address, the one shown last, or the newest.
function firstScene() {
  const { page, part } = pageAt(location.hash);
  const wanted = [page === 'scenes' ? Number(part) : 0, Number(localStorage.getItem(KEPT))];

  return wanted.find((number) => model.list.some((scene) => scene.number === number)) ?? model.list.at(-1)?.number ?? null;
}

function tellWhoWorked(before, now) {
  if (now.last.agent && before?.number === now.number && before.changed < now.changed) {
    showToast(`${now.last.agent} changed ${now.name}`);
  }
}

async function follow() {
  const known = model.list.find(({ number }) => number === model.chosen);
  if (!known) {
    const number = firstScene();
    if (number) {
      showScene(number);
    } else {
      scenesChanged({ chosen: null, scene: null });
    }
  } else if (!model.scene || known.changed > model.scene.changed) {
    const before = model.scene;
    await loadScene(known.number).catch(() => {});
    if (model.scene) {
      tellWhoWorked(before, model.scene);
    }
  }
}

function take({ scenes }) {
  scenesChanged({ list: scenes, isLoaded: true });
  follow();
}

function openAddressed() {
  const { page, part } = pageAt(location.hash);
  if (page === 'scenes' && part && model.list.some(({ number }) => number === Number(part))) {
    showScene(Number(part));
  }
}

let shownPage = '';
function renderOnOpen({ page }) {
  if (shownPage !== page) {
    shownPage = page;
    render();
  }
}

export function listenToScenes() {
  // On a phone the list would cover the scene, so it waits for its button.
  model.isSideShown = matchMedia('(width >= 768px)').matches;
  buildBar();
  buildLayers();
  buildNotes();
  onScenesChange(render);
  onScenesChange(() => model.chosen && localStorage.setItem(KEPT, String(model.chosen)));
  onChange(renderOnOpen);
  followScenePictures();
  byId('scenes-new').addEventListener('click', openNewScene);
  listenToAdding(isOpen);
  listenToScroll();
  listenToGestures();
  listenToNudges();
  listenToSceneKeys(isOpen);
  window.addEventListener('hashchange', openAddressed);
  new ResizeObserver(drawStage).observe(byId('scenes-canvas'));
  followServer('/api/scenes', { onNews: take, onOff: () => turnOffPage('scenes'), isLive: () => isOpen() || isEditingScene() });
}
