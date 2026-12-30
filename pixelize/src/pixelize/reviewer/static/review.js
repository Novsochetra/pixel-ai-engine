import { pngBlob } from '/js/decode.js';
import { byId, el } from '/js/dom.js';
import { shownRect } from '/js/player/sheet.js';
import { partOf, rectOf, unionOf } from '/js/select/part.js';
import { overlays } from '/js/stage.js';
import { activeDoc, changed, onChange, state } from '/js/store.js';
import { showsTiles } from '/js/tiles.js';
import { showToast } from '/js/toast.js';
import { startBefore } from '/js/work/before.js';
import { goTo } from '/js/work/go-to.js';
import { endSpot, setSpot } from '/js/work/spot.js';
import { startAsking } from './ask-part.js';
import { startClocks } from './clock.js';
import { listenToAgentReviews } from './from-agent.js';
import { askClaude } from './jobs.js';
import { drawMarks, marksOn, movedPlaces } from './marks.js';
import { buildPanel, renderPanel } from './panel.js';
import { placesInView } from './progress.js';
import { activeRecord, recordOf, setFound, setRecord, sizeOf } from './records.js';
import { startSceneReviews } from './scene.js';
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
  setSpot(doc, { who: 'Claude', does: 'reviews this', area });
  const body = await pngBlob(partOf(doc.pixels, area));
  const onPart = ({ title }) => {
    if (title) {
      setRecord(doc, { title });
      changed();
    }
  };
  const found = await askClaude('review', { query: { what: recordOf(doc).what || doc.name }, body, onPart });
  if (sizeOf(doc) !== size) {
    throw new Error('The picture changed its size while Claude looked at it. Review it again.');
  }

  setFound(doc, { ...found, places: movedPlaces(found.places, area), area, size });
  startBefore(doc);
  tell(doc, countText(doc.name, found.places));
}

async function review() {
  const doc = activeDoc();
  if (!doc?.pixels || recordOf(doc).isBusy || recordOf(doc).fixing) {
    return;
  }

  setRecord(doc, { isBusy: true, title: '', since: Date.now(), fixed: null, error: '' });
  try {
    await ask(doc);
  } catch (error) {
    setRecord(doc, { isBusy: false, error: error.message, found: null });
    tell(doc, error.message, 'error');
  }

  endSpot(doc);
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

const followed = new WeakMap();

// The view goes with Claude to each new place, and only then, so the user can look around in between.
function follow() {
  const doc = activeDoc();
  const { fixing, found } = activeRecord();
  if (!fixing || !found) {
    followed.delete(doc);

    return;
  }

  const places = placesInView(fixing);
  const isNew = places.length > 0 && followed.get(doc) !== places.join();
  if (isNew) {
    followed.set(doc, places.join());
    document.querySelector('.review-place[data-working="true"]')?.scrollIntoView({ block: 'nearest' });
    goTo(doc, places.map((number) => rectOf(found.places[number - 1].area)).reduce(unionOf));
  }
}

function render() {
  const { isBusy, fixing } = activeRecord();
  button.disabled = !activeDoc()?.pixels;
  button.setAttribute('aria-busy', String(isBusy || Boolean(fixing)));
  renderPanel();
  follow();
}

export function startReviews() {
  document.head.append(...['review', 'progress', 'ask'].map((name) => el('link', { rel: 'stylesheet', href: `/reviewer/${name}.css` })));
  button.innerHTML = ICON;
  byId('tiles').after(button);
  buildPanel(review);
  startAsking();
  overlays.add(drawPlaces);
  startClocks();
  startSceneReviews(ICON);
  listenToAgentReviews();
  onChange(render);
  changed();
}
