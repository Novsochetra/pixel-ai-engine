import { byId, el } from '../dom.js';
import { shownRect } from '../player/sheet.js';
import { box, overlays } from '../stage.js';
import { activeDoc, changed, onChange, state } from '../store.js';
import { changesOf, dropBefore } from './before.js';
import { isBefore, showBefore, showOriginal } from './compare.js';
import { goTo } from './go-to.js';
import { drawSpot } from './mark.js';
import { splitInMiddle } from './view-around.js';

// Over the canvas, while an agent works in the picture and after: where it is, and how it was before.

const parts = {};

export function countText({ count }) {
  return `${count.toLocaleString('en')} ${count === 1 ? 'pixel' : 'pixels'} changed`;
}

const placeOf = (doc) => doc.spot?.area ?? changesOf(doc).area;

function goToWork() {
  const area = placeOf(activeDoc());
  if (area) {
    goTo(activeDoc(), area);
  }
}

function close() {
  dropBefore(activeDoc());
  activeDoc().spot = null;
  activeDoc().cursors?.clear();
  changed();
}

// The line starts where it is seen: zoomed in, the middle of the picture can be off the canvas.
function choose(mode) {
  const doc = activeDoc();
  if (mode === 'split') {
    state.split = splitInMiddle(doc.view, { shown: shownRect(doc), box: box() });
  }

  showBefore(mode);
}

const choice = (mode, name, title) =>
  el('button', { type: 'button', title, 'data-before': mode, onClick: () => choose(mode) }, name);

function build() {
  parts.text = el('button', { class: 'work-bar__text', type: 'button', title: 'Go to this place', onClick: goToWork });
  parts.choices = el('div', { class: 'segmented', role: 'group', 'aria-label': 'Before and after' },
    choice('original', 'Before', 'Before the agent changed it (C)'),
    choice('split', 'Both', 'Before on the left, after on the right; drag the line'),
    choice('pixel', 'After', 'As it is now (C)'));
  parts.close = el('button', { class: 'icon-button', type: 'button', 'aria-label': 'Stop comparing', title: 'Stop comparing: the picture stays as it is', onClick: close }, '×');
  parts.bar = el('div', { class: 'work-bar', role: 'group', 'aria-label': 'What the agent did', hidden: true }, parts.text, parts.choices, parts.close);
  byId('stage').append(parts.bar);
}

const textOf = (doc) => [doc.spot && `${doc.spot.who} ${doc.spot.does}`, changesOf(doc).count > 0 && countText(changesOf(doc))].filter(Boolean).join(' · ');

function render() {
  const doc = activeDoc();
  const hasBefore = Boolean(doc?.pixels) && changesOf(doc).count > 0;
  if (isBefore() && !hasBefore) {
    showOriginal('pixel');

    return;
  }

  parts.bar.hidden = !hasBefore && !doc?.spot;
  if (parts.bar.hidden) {
    return;
  }

  parts.text.textContent = textOf(doc);
  parts.text.disabled = !placeOf(doc);
  parts.choices.hidden = !hasBefore;
  parts.close.hidden = !hasBefore;
  for (const button of parts.choices.children) {
    button.setAttribute('aria-pressed', String(button.dataset.before === state.mode && (isBefore() || state.mode === 'pixel')));
  }
}

export function startWorkBar() {
  build();
  overlays.add(drawSpot);
  onChange(render);
}
