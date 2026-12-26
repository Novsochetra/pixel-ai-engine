import { byId, el } from '/js/dom.js';
import { box } from '/js/stage.js';
import { activeDoc, changed } from '/js/store.js';
import { moveView, viewGoal } from '/js/zoom-motion.js';
import { activeRecord, setRecord } from './records.js';
import { viewOfPlace } from './spots.js';

const INTRO = 'Claude looks at this picture beside art you like, and marks what to fix. It costs about 10 cents of your API credit and sends the picture to Anthropic.';

const parts = {};

function choose(index) {
  const doc = activeDoc();
  const { chosen, found } = activeRecord();
  const isChosen = chosen !== index;
  setRecord(doc, { chosen: isChosen ? index : null });
  if (isChosen) {
    moveView(doc, viewOfPlace(doc, found.places[index], { view: viewGoal(doc), box: box() }));
  }

  changed();
}

function clear() {
  setRecord(activeDoc(), { found: null, chosen: null, error: '' });
  // The button just pressed turns off, which would drop the keyboard's place on the page.
  parts.start.focus();
  changed();
}

function nameIt() {
  if (activeDoc()) {
    setRecord(activeDoc(), { what: parts.what.value });
  }
}

const placeRow = (place, index, chosen) =>
  el('li', {},
    el('button', { class: 'review-place', type: 'button', 'aria-pressed': String(index === chosen), title: 'Show this place', onClick: () => choose(index) },
      el('span', { class: 'review-place__number' }, String(index + 1)),
      el('span', { class: 'review-place__wrong' }, place.wrong),
      el('span', { class: 'review-place__fix' }, place.fix)));

function resultOf({ found, chosen, error, isBusy }) {
  if (isBusy) {
    return [el('p', { class: 'note' }, 'Claude looks at the picture. This takes a minute or two.')];
  }

  if (error) {
    return [el('p', { class: 'review-error' }, error)];
  }

  if (!found) {
    return [];
  }

  const good = found.places.length === 0 && el('p', { class: 'note' }, 'Nothing to fix.');

  return [
    good || el('ol', { class: 'review-places' }, ...found.places.map((place, index) => placeRow(place, index, chosen))),
    el('p', { class: 'note' }, `Keep: ${found.keep}`),
    el('p', { class: 'note' }, `Used about ${found.cents} cents. You have the last word.`),
  ];
}

export function buildPanel(review) {
  parts.what = el('input', { class: 'review-what', type: 'text', maxlength: '200', placeholder: 'wall tile, far behind', 'aria-label': 'What it is', onInput: nameIt });
  parts.start = el('button', { class: 'primary-button', type: 'button', onClick: review }, 'Review');
  parts.clear = el('button', { class: 'secondary-button', type: 'button', onClick: clear }, 'Clear marks');
  parts.result = el('div', { class: 'review-result', 'aria-live': 'polite' });
  parts.count = el('span', { class: 'dock-panel__count' });

  const panel = el('details', { class: 'dock-panel', open: true },
    el('summary', {}, 'Review ', parts.count),
    el('div', { class: 'dock-panel__body' },
      el('p', { class: 'note' }, INTRO),
      el('label', { class: 'row' }, el('span', { class: 'row__label' }, 'What it is'), parts.what),
      el('div', { class: 'actions' }, parts.start, parts.clear),
      parts.result));
  byId('palette-panel').closest('details').before(panel);
}

let shown = null;

// Built again only when the review changes, so a place keeps its focus while the pointer moves.
export function renderPanel() {
  const doc = activeDoc();
  const record = activeRecord();
  parts.start.disabled = !doc?.pixels;
  parts.start.setAttribute('aria-disabled', String(record.isBusy));
  parts.clear.disabled = !record.found && !record.error;
  if (parts.what.value !== record.what) {
    parts.what.value = record.what;
  }

  const signature = JSON.stringify([doc?.id, record]);
  if (shown === signature) {
    return;
  }

  shown = signature;
  parts.count.textContent = record.found ? String(record.found.places.length) : '';
  const focused = [...parts.result.querySelectorAll('button')].indexOf(document.activeElement);
  parts.result.replaceChildren(...resultOf(record));
  parts.result.querySelectorAll('button')[focused]?.focus();
}
