import { byId, el } from '../dom.js';
import { stageBox } from './camera.js';
import { boxInView, rowsOf } from './facts.js';
import { rowOf } from './layer-row.js';
import { model, scenesChanged, select } from './model.js';
import { edit } from './requests.js';

// The list of layers, the front one on top. A row dragged up or down changes what lies in front.

let shownKey = '';
let dragged = [];

// The view changes with every step of the hand; the list then changes only when other layers come in sight.
function rowsNow() {
  const seen = model.onlySeen && model.view ? boxInView(model.view, stageBox()) : null;

  return rowsOf(model.scene, { folded: model.folded, seen });
}

const looksOf = (rows) => {
  const looks = new Map(model.scene.pictures.map(({ id, look }) => [id, look]));

  return rows.map(({ row }) => [row, looks.get(row.picture)]);
};

// The rows stay the same ones, as the second press of a double press must meet the row of the first.
function markChosen() {
  for (const row of byId('scenes-layers').children) {
    const isOn = model.selected.has(Number(row.dataset.id));
    row.dataset.chosen = String(isOn);
    row.querySelector('.layer__name')?.setAttribute('aria-pressed', String(isOn));
  }
}

export function renderLayers() {
  const rows = rowsNow();
  const key = JSON.stringify([model.scene.number, looksOf(rows), [...model.folded]]);
  // A name being typed stays; the news then shows when it is done.
  if (key !== shownKey && !byId('scenes-layers').querySelector('.layer__rename')) {
    shownKey = key;
    byId('scenes-layers').replaceChildren(...rows.map(rowOf));
    byId('scenes-no-layers').hidden = rows.length > 0;
  }

  markChosen();
}

export function showChosenRow() {
  byId('scenes-layers').querySelector('[data-chosen="true"]')?.scrollIntoView({ block: 'nearest' });
}

const rowAt = ({ target }) => target.closest('.layer');

function isUpperHalf(event, row) {
  const { top, height } = row.getBoundingClientRect();

  return event.clientY < top + height / 2;
}

function clearDrop() {
  byId('scenes-layers').querySelectorAll('[data-drop]').forEach((row) => delete row.dataset.drop);
}

// Over the lower half of an open group's own row, a layer goes into that group.
function dropAt(event, row) {
  const isGroup = row.classList.contains('layer--group');
  if (isUpperHalf(event, row)) {
    return 'before';
  }

  return isGroup && !model.folded.has(Number(row.dataset.id)) ? 'into' : 'after';
}

function onStart(event) {
  const id = Number(rowAt(event).dataset.id);
  if (!model.selected.has(id)) {
    select([id]);
  }

  dragged = [...model.selected];
  event.dataTransfer.effectAllowed = 'move';
  event.dataTransfer.setData('text/plain', String(id));
}

function onOver(event) {
  const row = rowAt(event);
  clearDrop();
  if (row && dragged.length && !dragged.includes(Number(row.dataset.id))) {
    event.preventDefault();
    row.dataset.drop = dropAt(event, row);
  }
}

const PLACES = { before: (id) => ({ in_front_of: id }), after: (id) => ({ behind: id }), into: (id) => ({ into: id }) };

function onDrop(event) {
  const row = rowAt(event);
  event.preventDefault();
  clearDrop();
  if (row && dragged.length) {
    edit([{ do: 'order', layers: dragged, ...PLACES[dropAt(event, row)](Number(row.dataset.id)) }]);
  }

  dragged = [];
}

export function buildLayers() {
  const list = byId('scenes-layers');
  const only = el('input', { type: 'checkbox', onChange: ({ target }) => scenesChanged({ onlySeen: target.checked }) });
  byId('scenes-only').append(only, 'Only what I see');
  list.addEventListener('dragstart', onStart);
  list.addEventListener('dragover', onOver);
  list.addEventListener('dragleave', clearDrop);
  list.addEventListener('drop', onDrop);
  list.addEventListener('dragend', () => {
    dragged = [];
    clearDrop();
  });
}
