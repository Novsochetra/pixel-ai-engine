import { byId } from '/shared/js/dom.js';
import {
  choose,
  openScan,
  refresh,
  remove,
  saveCircle,
  settle,
  showDone,
  showKind,
  showWhole,
  startCircling,
  stopCircling,
  zoomStep,
} from './acts.js';
import { listenToKeys } from './keys.js';
import { listenToPointer } from './pointer.js';
import { draw, enterZone, useActions } from './show.js';
import { state } from './state.js';

const LOOK_AGAIN = 5000;

function switchTheme() {
  const root = document.documentElement;
  root.dataset.theme = root.dataset.theme === 'dark' ? 'light' : 'dark';
  localStorage.setItem('scene-checker-theme', root.dataset.theme);
}

function listenToButtons() {
  byId('scans').addEventListener('change', (event) => openScan(Number(event.target.value)));
  byId('zones').addEventListener('change', (event) => enterZone(event.target.value));
  byId('theme').addEventListener('click', switchTheme);
  byId('circle').addEventListener('click', () => (state.circling ? stopCircling() : startCircling()));
  byId('larger').addEventListener('click', () => zoomStep(true));
  byId('smaller').addEventListener('click', () => zoomStep(false));
  byId('fit').addEventListener('click', showWhole);
  byId('cancel').addEventListener('click', stopCircling);
  byId('shown').addEventListener('click', ({ target }) => target.dataset.shown && showDone(target.dataset.shown));
  byId('note').addEventListener('submit', (event) => {
    event.preventDefault();
    saveCircle(state.circle, byId('words').value);
  });
}

// An agent can add its marks while the page is open. A stopped server must not fill the page with
// errors, so a failed look is left for the next one.
async function lookAgain() {
  if (document.hidden || state.circling || !state.data) {
    return;
  }

  const before = JSON.stringify(state.data.report);
  await refresh().catch(() => {});
  if (JSON.stringify(state.data.report) !== before) {
    draw();
  }
}

useActions({ choose, settle, remove, showKind });
listenToButtons();
listenToPointer();
listenToKeys();
addEventListener('resize', () => state.data && (state.whole ? showWhole() : draw()));
setInterval(lookAgain, LOOK_AGAIN);
openScan(0);
