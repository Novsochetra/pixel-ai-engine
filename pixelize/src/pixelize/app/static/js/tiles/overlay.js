import { byId, el } from '../dom.js';
import { showToast } from '../toast.js';
import { model, tilesChanged } from './model.js';
import { onStage, spotIn } from './places.js';
import { askTiles } from './requests.js';

// Marks and notes lie over the canvas as buttons, so a click, a finger and the keyboard all reach them.
let shown = '';
let placed = [];
let pictures = [];

function noteForm(set, { box, step }) {
  const field = el('input', { type: 'text', 'aria-label': 'What is wrong here?', placeholder: 'What is wrong here?', maxlength: '300' });
  const close = () => tilesChanged({ draft: null });
  const save = async (event) => {
    event.preventDefault();
    const spot = spotIn(pictures, box);
    if (!spot) {
      showToast('Circle a spot on one of the pictures.', 'error');

      return;
    }

    if (await askTiles('note', { set: set.number, step, ...spot, words: field.value })) {
      close();
    }
  };

  const form = el('form', { class: 'tile-note-form', onSubmit: save, onKeydown: (event) => event.key === 'Escape' && close() },
    field, el('button', { class: 'primary-button', type: 'submit' }, 'Save'), el('button', { class: 'secondary-button', type: 'button', onClick: close }, 'Cancel'));
  requestAnimationFrame(() => field.focus());

  return form;
}

function spotsOf(set, { kind: step }) {
  const marks = set.marks.map((mark, i) => ({ id: `mark ${i + 1}`, kind: 'mark', label: String(i + 1), ...mark }));
  const notes = set.notes.map((note) => ({ id: `note ${note.number}`, kind: 'note', label: String(note.number), ...note }));
  const draft = model.draft ? [{ id: 'draft', kind: 'note', label: '', words: '', box: model.draft.box }] : [];

  const kept = [...marks, ...notes].filter((spot) => spot.step === step).map((spot) => ({ ...spot, box: onStage(pictures, spot) }));

  return [...kept, ...draft].filter(({ box }) => box);
}

function spotButton({ id, kind, label, words, is_done: isDone = false }) {
  return el('button', { class: `tile-spot tile-spot--${kind}`, type: 'button', title: words, 'aria-label': `${id}: ${words}`, 'data-done': String(isDone),
    'aria-pressed': String(model.spot === id), onClick: () => tilesChanged({ spot: id, drawer: 'check' }) }, el('span', { class: 'tile-spot__label' }, label));
}

function build(set, stage) {
  const spots = spotsOf(set, stage);
  const isAsking = Boolean(model.draft?.isDone);
  const signature = JSON.stringify([set.number, stage.kind, model.spot, isAsking, spots.map(({ box, ...facts }) => facts)]);
  if (shown === signature) {
    placed.forEach((item, i) => (item.box = spots[Math.min(i, spots.length - 1)].box));

    return;
  }

  shown = signature;
  placed = spots.map((spot) => ({ element: spotButton(spot), box: spot.box }));
  if (isAsking) {
    placed.push({ element: noteForm(set, { box: model.draft.box, step: stage.kind }), box: model.draft.box, isForm: true });
  }

  byId('tiles-overlay').replaceChildren(...placed.map(({ element }) => element));
}

function place({ element, box, isForm }, { x, y, zoom }) {
  const [left, top, right, bottom] = box;
  const at = { left: x + left * zoom, top: y + (isForm ? bottom * zoom + 8 : top * zoom) };
  if (isForm) {
    const { clientWidth, clientHeight } = byId('tiles-overlay');
    at.left = Math.max(8, Math.min(at.left, clientWidth - element.offsetWidth - 8));
    at.top = Math.max(8, Math.min(at.top, clientHeight - element.offsetHeight - 8));
  } else {
    Object.assign(element.style, { inlineSize: `${(right - left) * zoom}px`, blockSize: `${(bottom - top) * zoom}px` });
  }

  element.style.translate = `${at.left}px ${at.top}px`;
}

export function placeOverlay(set, view, stage) {
  byId('tiles-overlay').hidden = false;
  pictures = stage.placed;
  build(set, stage);
  placed.forEach((item) => place(item, view));
}
