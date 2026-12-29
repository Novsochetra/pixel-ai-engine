import { byId, el } from '../dom.js';
import { VIEWS } from './bar-facts.js';
import { KINDS } from './facts.js';
import { byHandWords } from './linked.js';
import { chosenSet, model, tilesChanged } from './model.js';
import { askTiles } from './requests.js';
import { settingsForm } from './settings-form.js';

function part(title, ...children) {
  return el('section', { class: 'tile-part' }, el('h2', { class: 'tile-part__title' }, title), ...children);
}

function visit(id, spot) {
  tilesChanged({ spot: id, step: spot.step, draft: null, target: spot.box ? spot : null });
}

const stepName = (name) => VIEWS.find(([step]) => step === name)?.[1] ?? 'Test room';

function markRow(mark, i) {
  const id = `mark ${i + 1}`;

  return el('li', {}, el('button', { class: 'tile-row', type: 'button', 'aria-pressed': String(model.spot === id), onClick: () => visit(id, mark) },
    el('span', { class: 'tile-row__number' }, String(i + 1)), el('span', {}, el('span', { class: 'tile-row__place' }, mark.box ? stepName(mark.step) : 'Not in this room'), mark.words)));
}

function marksPart(set) {
  const words = set.marks.length ? null : el('p', { class: 'note' }, set.state === 'ready' ? 'Nothing found. You have the last word.' : 'Not looked at yet.');

  return part(`Looks wrong (${set.marks.length})`, words, el('ol', { class: 'tile-rows' }, ...set.marks.map(markRow)));
}

function noteRow(set, note) {
  const id = `note ${note.number}`;
  const send = (body) => askTiles('answer', { set: set.number, note: note.number, ...body });

  return el('li', { class: 'tile-note', 'data-done': String(note.is_done) },
    el('button', { class: 'tile-row', type: 'button', 'aria-pressed': String(model.spot === id), onClick: () => visit(id, note) },
      el('span', { class: 'tile-row__number tile-row__number--note' }, String(note.number)), el('span', {}, el('span', { class: 'tile-row__place' }, stepName(note.step)), note.words)),
    note.answer ? el('p', { class: 'tile-note__answer' }, `${set.agent || 'Answer'}: ${note.answer}`) : null,
    el('div', { class: 'tile-note__buttons' },
      el('button', { class: 'text-button', type: 'button', onClick: () => send({ done: !note.is_done, answer: note.answer }) }, note.is_done ? 'Not done yet' : 'Done'),
      el('button', { class: 'text-button', type: 'button', onClick: () => send({ remove: true }) }, 'Remove')));
}

function notesPart(set) {
  const hint = set.notes.length ? null : el('p', { class: 'note' }, 'Press Circle, drag round a bad spot and say what is wrong. The agent reads it. It works in every step.');

  return part(`Your notes (${set.notes.length})`, hint, el('ol', { class: 'tile-rows' }, ...set.notes.map((note) => noteRow(set, note))));
}

function byHandPart(set) {
  const words = byHandWords(set);

  return words ? part('Pixels', el('p', { class: 'note' }, `${words}. They stay when the set is made again, where the art is the same.`)) : null;
}

function removeSet(set) {
  if (window.confirm(`Remove ${set.name}? Its paintings, tiles and notes go too. This cannot be undone.`)) {
    askTiles('remove', { set: set.number });
  }
}

function filesPart(set) {
  const sources = Object.entries(set.sources).map(([name, source]) => el('p', { class: 'note tile-source' }, `${name}: ${source || 'no name'}`));

  return part('Paintings', ...sources, el('button', { class: 'text-button tile-remove', type: 'button', onClick: () => removeSet(set) }, 'Remove this set…'));
}

function headPart(title, words) {
  const close = () => tilesChanged({ drawer: '', spot: '' });

  return el('header', { class: 'tile-head' }, el('h1', { class: 'tile-head__name' }, title),
    el('button', { class: 'icon-button', type: 'button', 'aria-label': 'Close', title: 'Close (Esc)', onClick: close }, '×'), words ? el('p', { class: 'note' }, words) : null);
}

function aboutParts(set) {
  const kind = KINDS.find(([name]) => name === set.settings.kind)[1];

  return [headPart('Settings', `${set.name}. ${kind}, ${set.tile} px tiles, by ${set.agent || 'you'}.`), settingsForm(set), filesPart(set)];
}

const DRAWERS = {
  check: (set) => [headPart('To check'), marksPart(set), notesPart(set), byHandPart(set)].filter(Boolean),
  about: aboutParts,
};

let shown = '';

// Built again only when what it shows changes, so a field keeps what is typed in it.
export function renderPanel() {
  const set = chosenSet();
  const { drawer } = model;
  const panel = byId('tiles-panel');
  panel.hidden = !drawer;
  const signature = JSON.stringify([drawer, set, model.spot]);
  if (drawer && shown !== signature) {
    shown = signature;
    panel.replaceChildren(...DRAWERS[drawer](set));
  }
}
