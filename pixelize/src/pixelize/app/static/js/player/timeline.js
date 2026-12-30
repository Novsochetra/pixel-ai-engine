import { layerOf } from '../decode.js';
import { byId, el, icon } from '../dom.js';
import { activeDoc, changed, state } from '../store.js';
import { drawnPart, inkOf } from './grid.js';
import { frameIndex, framesOf, chooseRow, foundGrid, openSheet, shownRect, showFrame, stripsIn } from './sheet.js';
import { locationOf, setDuration, setSpeed, shownDuration } from './timing.js';
import { pause } from './playback.js';

const SPEEDS = [4, 6, 8, 10, 12, 15, 20, 24, 30];
const THUMB = 40;

let shown = '';

function chooseFrame(index) {
  pause();
  showFrame(activeDoc(), index);
  changed();
}

function thumb(doc, part, index) {
  const ratio = window.devicePixelRatio || 1;
  const picture = el('canvas', { width: THUMB * ratio, height: THUMB * ratio });
  const context = picture.getContext('2d');
  const scale = (THUMB * ratio) / Math.max(part.width, part.height);
  const [width, height] = [part.width * scale, part.height * scale];
  // Far smaller than the frame, sharp pixels would drop whole lines of it.
  context.imageSmoothingEnabled = scale < 1;
  context.drawImage(doc.layer, part.x, part.y, part.width, part.height,
    (picture.width - width) / 2, (picture.height - height) / 2, width, height);

  return el('button', { class: 'film-frame', type: 'button', 'aria-label': `Frame ${index + 1}`, title: `Frame ${index + 1}`, onClick: () => chooseFrame(index) }, picture);
}

function rowChoices(doc) {
  const strips = stripsIn(doc);
  const rows = strips.map(({ row, frames }) => new Option(`Row ${row + 1} (${frames.length})`, String(row)));

  return strips.length > 1 ? [...rows, new Option('All rows', 'all')] : rows;
}

// Built again only when the frames change, so a thumbnail can be clicked while the frames play.
function renderFrames(doc) {
  const { grid, row } = doc.sheet;
  const signature = `${doc.id}:${doc.version}:${grid.columns}x${grid.rows}:${row}:${framesOf(doc).length}`;
  if (shown === signature) {
    return;
  }

  shown = signature;
  doc.layer ??= layerOf(doc.pixels);
  const frames = framesOf(doc);
  const part = drawnPart(inkOf(doc.pixels), frames);
  byId('filmstrip').replaceChildren(...frames.map(({ x, y }, index) => thumb(doc, { ...part, x: x + part.x, y: y + part.y }, index)));
  byId('frame-row').replaceChildren(...rowChoices(doc));
  byId('frame-row').value = String(row);
  byId('frame-columns').value = String(grid.columns);
  byId('frame-rows').value = String(grid.rows);
}

function markCurrent(index) {
  const strip = byId('filmstrip');
  const last = strip.querySelector('[aria-current]');
  const current = strip.children[index];
  if (last === current) {
    return;
  }

  last?.removeAttribute('aria-current');
  current.setAttribute('aria-current', 'true');
  current.scrollIntoView({ block: 'nearest', inline: 'nearest' });
}

function renderPlay() {
  const button = byId('frame-play');
  const name = state.playing ? 'Pause' : 'Play';
  if (button.getAttribute('aria-label') !== name) {
    button.setAttribute('aria-label', name);
    button.title = `${name} (P)`;
    button.replaceChildren(icon(state.playing ? 'i-pause' : 'i-play'));
  }
}

export function renderTimeline() {
  const doc = activeDoc();
  const isOpen = Boolean(doc?.sheet);
  byId('timeline').hidden = !isOpen;
  byId('frames').disabled = !doc?.pixels;
  byId('frames').setAttribute('aria-pressed', String(isOpen));
  if (!isOpen) {
    return;
  }

  byId('frame-speed').value = String(doc.sheet.grid.fps ?? state.fps);
  const index = frameIndex(doc);
  renderFrames(doc);
  markCurrent(index);
  renderPlay();
  byId('frame-number').textContent = `${index + 1} / ${framesOf(doc).length}`;
  byId('frame-onion').setAttribute('aria-pressed', String(state.onion));
  const duration = byId('frame-duration');
  if (document.activeElement !== duration) {
    duration.value = shownDuration(doc, shownRect(doc)) ?? '';
  }
}

function readGrid() {
  const { pixels } = activeDoc();
  const read = (id, most) => Math.min(most, Math.max(1, Math.round(Number(byId(id).value)) || 1));

  return { columns: read('frame-columns', pixels.width), rows: read('frame-rows', pixels.height) };
}

function cut(grid) {
  pause();
  openSheet(activeDoc(), grid);
  shown = '';
  changed();
}

export function listenToTimeline(actions) {
  const clicks = { frames: actions.toggleFrames, 'frame-previous': actions.previousFrame, 'frame-play': actions.togglePlay, 'frame-next': actions.nextFrame, 'frame-onion': actions.toggleOnion, 'frame-add': actions.addFrame, 'frame-find': () => cut(foundGrid(activeDoc())), 'frame-close': actions.toggleFrames };
  for (const [id, action] of Object.entries(clicks)) {
    byId(id).addEventListener('click', action);
  }

  byId('frame-duration').addEventListener('change', ({ target }) => {
    const doc = activeDoc();
    if (!doc?.sheet || !target.validity.valid) {
      return;
    }

    pause();
    setDuration(doc, locationOf(doc, shownRect(doc)), target.value ? Number(target.value) : null);
    target.blur();
  });

  const speed = byId('frame-speed');
  speed.append(...SPEEDS.map((fps) => new Option(`${fps} fps`, String(fps))));
  speed.addEventListener('change', () => setSpeed(Number(speed.value)));
  byId('frame-row').addEventListener('change', (event) => {
    chooseRow(activeDoc(), event.target.value === 'all' ? 'all' : Number(event.target.value));
    changed();
  });
  // A list that keeps the focus also keeps the keys, so P and the arrows would not reach the frames.
  ['frame-row', 'frame-speed'].forEach((id) => byId(id).addEventListener('change', ({ target }) => target.blur()));
  ['frame-columns', 'frame-rows'].forEach((id) => byId(id).addEventListener('change', () => cut(readGrid())));
}
