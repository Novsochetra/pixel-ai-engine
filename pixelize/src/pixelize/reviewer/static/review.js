import { answer } from '/js/api.js';
import { pngBlob } from '/js/decode.js';
import { byId, el } from '/js/dom.js';
import { shownRect } from '/js/player/sheet.js';
import { partOf } from '/js/select/part.js';
import { overlays } from '/js/stage.js';
import { activeDoc, changed, onChange, state } from '/js/store.js';
import { showsTiles } from '/js/tiles.js';
import { showToast } from '/js/toast.js';
import { drawMarks, marksOn, movedPlaces } from './marks.js';
import { buildPanel, renderPanel } from './panel.js';
import { activeRecord, recordOf, setRecord, sizeOf } from './records.js';
import { reviewedArea } from './spots.js';

const ICON = '<svg class="icon" viewBox="0 0 16 16"><circle cx="6.5" cy="6.5" r="4.5"/><path d="m10 10 4 4M4.5 6.6l1.4 1.4 2.6-2.8"/></svg>';

const button = el('button', { class: 'icon-button', type: 'button', id: 'review', 'aria-label': 'Review', title: 'Review: Claude marks what to fix', onClick: review });

function countText(name, { length }) {
  if (length === 0) {
    return `Reviewed ${name}: nothing to fix.`;
  }

  return `Reviewed ${name}: ${length} ${length === 1 ? 'place' : 'places'} to fix.`;
}

// A picture can be closed while Claude looks at it; then there is nobody to tell.
function tell(doc, message, kind) {
  if (state.docs.includes(doc)) {
    showToast(message, kind);
  }
}

async function ask(doc) {
  const area = reviewedArea(doc);
  const size = sizeOf(doc);
  const query = new URLSearchParams({ what: recordOf(doc).what || doc.name });
  const body = await pngBlob(partOf(doc.pixels, area));
  const found = await fetch(`/api/reviewer?${query}`, { method: 'POST', body }).then(answer);
  if (sizeOf(doc) !== size) {
    throw new Error('The picture changed its size while Claude looked at it. Review it again.');
  }

  setRecord(doc, { found: { ...found, places: movedPlaces(found.places, area), size }, chosen: null, isBusy: false });
  tell(doc, countText(doc.name, found.places));
}

async function review() {
  const doc = activeDoc();
  if (!doc?.pixels || recordOf(doc).isBusy) {
    return;
  }

  setRecord(doc, { isBusy: true, error: '' });
  changed();
  try {
    await ask(doc);
  } catch (error) {
    setRecord(doc, { isBusy: false, error: error.message, found: null });
    tell(doc, error.message, 'error');
  }

  changed();
}

function drawPlaces(context, doc, rect) {
  const { found, chosen } = recordOf(doc);
  if (!found || showsTiles(doc)) {
    return;
  }

  const style = getComputedStyle(document.documentElement);
  const marks = marksOn(found.places, { shown: shownRect(doc), rect, zoom: doc.view.zoom });
  drawMarks(context, marks, { colour: style.getPropertyValue('--danger'), ink: style.getPropertyValue('--app'), chosen });
}

function render() {
  const { isBusy } = activeRecord();
  button.disabled = !activeDoc()?.pixels;
  button.setAttribute('aria-busy', String(isBusy));
  renderPanel();
}

export function startReviews() {
  document.head.append(el('link', { rel: 'stylesheet', href: '/reviewer/review.css' }));
  button.innerHTML = ICON;
  byId('tiles').after(button);
  buildPanel(review);
  overlays.add(drawPlaces);
  onChange(render);
  changed();
}
