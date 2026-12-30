import { byId, el } from '/js/dom.js';
import { rectOf } from '/js/select/part.js';
import { activeDoc, changed } from '/js/store.js';
import { goTo } from '/js/work/go-to.js';
import { clock } from './clock.js';
import { fixPart } from './fix-panel.js';
import { placeRow } from './place-row.js';
import { activeRecord, setRecord } from './records.js';

const INTRO = 'Claude looks at this picture beside art you like, and marks what to fix. It costs about 10 cents of your API credit and sends the picture to Anthropic.';

const parts = {};

function choose(index) {
  const doc = activeDoc();
  const { chosen, found } = activeRecord();
  const isChosen = chosen !== index;
  setRecord(doc, { chosen: isChosen ? index : null });
  if (isChosen) {
    goTo(doc, rectOf(found.places[index].area));
  }

  changed();
}

function clear() {
  setRecord(activeDoc(), { found: null, chosen: null, fixed: null, outcomes: {}, says: {}, error: '' });
  // The button just pressed turns off, which would drop the keyboard's place on the page.
  parts.start.focus();
  changed();
}

function nameIt() {
  if (activeDoc()) {
    setRecord(activeDoc(), { what: parts.what.value });
  }
}

// Parts the user marked themself come without a review.
function reviewNotes({ keep, by, cents }) {
  return by ? [el('p', { class: 'note' }, `Keep: ${keep}`), el('p', { class: 'note' }, `Reviewed by ${by}, for about ${cents} cents. You have the last word.`)] : [];
}

function resultOf(record) {
  const { found, error, isBusy, since, title } = record;
  if (isBusy) {
    return [el('p', { class: 'review-now' }, el('span', {}, 'Claude looks at the picture'), clock(since)), el('p', { class: 'note' }, title ? `“${title}”` : 'This takes a minute or two.')];
  }

  if (error) {
    return [el('p', { class: 'review-error' }, error)];
  }

  if (!found) {
    return fixPart(record);
  }

  const good = found.places.length === 0 && el('p', { class: 'note' }, 'Nothing to fix.');

  return [
    ...fixPart(record),
    good || el('ol', { class: 'review-places' }, ...found.places.map((_, index) => placeRow(activeDoc(), record, { index, onChoose: choose }))),
    ...reviewNotes(found),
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
  parts.start.setAttribute('aria-disabled', String(record.isBusy || Boolean(record.fixing)));
  parts.clear.disabled = Boolean(record.fixing) || (!record.found && !record.error);
  if (parts.what.value !== record.what) {
    parts.what.value = record.what;
  }

  // While Claude draws, the pixels change many times a second; its turns are often enough here.
  const version = record.fixing ? null : doc?.version;
  const signature = JSON.stringify([doc?.id, version, Boolean(doc?.before), record]);
  // A button replaced between press and release would lose the click.
  if (shown === signature || parts.result.matches(':active')) {
    return;
  }

  shown = signature;
  parts.count.textContent = record.found ? String(record.found.places.length) : '';
  const focused = [...parts.result.querySelectorAll('button')].indexOf(document.activeElement);
  parts.result.replaceChildren(...resultOf(record));
  parts.result.querySelectorAll('button')[focused]?.focus();
}
