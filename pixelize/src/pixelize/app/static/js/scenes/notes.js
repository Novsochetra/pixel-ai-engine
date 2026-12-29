import { byId, el } from '../dom.js';
import { goToBox, stageBox } from './camera.js';
import { model, scenesChanged } from './model.js';
import { edit } from './requests.js';
import { closeScroll, openScroll } from './scroll-view.js';

// What looks wrong, and where: marked by the user, by agents or by the reviewer.

let shownKey = '';

const boxOfNote = ([left, top, right, bottom]) => ({ left, top, right, bottom });

function goTo(note) {
  scenesChanged({ note: note.id });
  if (note.scroll !== null) {
    openScroll(note.scroll);

    return;
  }

  closeScroll();
  goToBox(boxOfNote(note.box));
}

const whoOf = ({ by, is_review: isReview }) => (isReview ? 'Reviewer' : by || 'You');

function noteRow(note) {
  const { id, words, fix, answer, is_done: isDone } = note;
  const act = (title, body) => el('button', { class: 'text-button', type: 'button', onClick: () => edit([body]) }, title);

  return el('li', { class: 'tile-note', 'data-done': String(isDone) },
    el('button', { class: 'tile-row', type: 'button', 'aria-pressed': String(id === model.note), onClick: () => goTo(note) },
      el('span', { class: 'tile-row__number tile-row__number--note' }, isDone ? '✓' : '!'),
      el('span', {}, words, fix ? el('span', { class: 'tile-row__place' }, `Fix: ${fix}`) : null, el('span', { class: 'tile-row__place' }, whoOf(note)))),
    answer ? el('p', { class: 'tile-note__answer' }, answer) : null,
    el('div', { class: 'tile-note__buttons' }, act(isDone ? 'Not done' : 'Done', { do: 'answer_note', note: id, done: !isDone }), act('Remove', { do: 'remove_note', note: id })));
}

export function renderNotes() {
  const notes = [...model.scene.notes].sort((one, other) => one.is_done - other.is_done || other.id - one.id);
  const key = JSON.stringify([notes, model.note, model.scene.number]);
  if (key !== shownKey) {
    shownKey = key;
    byId('scenes-notes').replaceChildren(...notes.map(noteRow));
    byId('scenes-no-notes').hidden = notes.length > 0;
  }
}

async function sendDraft(event) {
  event.preventDefault();
  const words = new FormData(event.currentTarget).get('words').trim();
  const { left, top, right, bottom } = model.draft;
  scenesChanged({ draft: null, tool: 'point' });
  if (words) {
    await edit([{ do: 'note', words, box: [left, top, right, bottom] }]);
  }
}

const EDGE = 8;

export function placeDraft() {
  const form = byId('scenes-draft');
  const wasHidden = form.hidden;
  form.hidden = !model.draft;
  if (!model.draft || !model.view) {
    return;
  }

  const { zoom, x, y } = model.view;
  const { width, height } = stageBox();
  const within = (value, most) => Math.round(Math.max(EDGE, Math.min(value, most - EDGE)));
  form.style.translate = `${within(x + model.draft.left * zoom, width - form.offsetWidth)}px ${within(y + model.draft.bottom * zoom + EDGE, height - form.offsetHeight)}px`;
  if (wasHidden) {
    form.reset();
    form.elements.words.focus();
  }
}

export function buildNotes() {
  const form = byId('scenes-draft');
  form.append(el('input', { type: 'text', name: 'words', placeholder: 'What looks wrong here?', maxlength: '300', 'aria-label': 'What looks wrong here?', autocomplete: 'off' }),
    el('button', { class: 'primary-button', type: 'submit' }, 'Add'));
  form.addEventListener('submit', sendDraft);
  form.addEventListener('keydown', ({ key }) => key === 'Escape' && scenesChanged({ draft: null, tool: 'point' }));
}
