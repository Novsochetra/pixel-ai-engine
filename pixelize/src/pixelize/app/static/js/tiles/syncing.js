import { answer } from '../api.js';
import { settle } from '../changes.js';
import { bufferFromUrl } from '../decode.js';
import { createHistory } from '../history.js';
import { copyBuffer, paletteOf } from '../pixels.js';
import { selectionOf } from '../select/selection.js';
import { changed, state } from '../store.js';
import { showToast } from '../toast.js';
import { hasUnsent } from './linked.js';
import { pictureAddress } from './requests.js';
import { drawnSince, isSameSize, merged, reviseWith } from './touches.js';

// Between a tile picture in the editor and its set: each stroke goes there, and what changed there comes back.

const LOOK_AGAIN = 40;
const TRY_AGAIN = 3000;
const NO_TILE = 'Air, water and the wall behind are no tile, so nothing changed there.';

async function untilHandIsUp() {
  while (state.isDrawing) {
    await new Promise((resolve) => setTimeout(resolve, LOOK_AGAIN));
  }
}

// One thing at a time for each tab, so a picture from before a stroke never lands on it.
function inTurn(doc, task) {
  const turn = (doc.ofSet.work ?? Promise.resolve()).then(() => doc.ofSet && task());
  doc.ofSet.work = turn.catch(() => {});

  return turn;
}

function show(doc, pixels) {
  const selection = selectionOf(doc);
  doc.pixels = pixels;
  settle(doc, selection);
}

export function letGo(doc, reason) {
  doc.ofSet = null;
  showToast(`${doc.name} is a picture of its own now: ${reason}`);
  changed();
}

function takeWhole(doc, next) {
  doc.view = isSameSize(doc.pixels, next) ? doc.view : null;
  doc.history = createHistory();
  doc.before = null;
  show(doc, copyBuffer(next));
}

function takeIn(doc, next) {
  const { base } = doc.ofSet;
  doc.history.revise(reviseWith(base, next));
  show(doc, merged({ base, now: doc.pixels, next }));
}

// What is saved with the set is saved, so the agent that opened the tab may close it.
function noteSaved(doc) {
  if (doc.opened) {
    doc.opened.saved = doc.version;
  }
}

export const coloursOf = async (set) => paletteOf(await bufferFromUrl(pictureAddress(set, 'pixels')));

export const isNewer = (set, link) => link.edition !== set.edition || link.drawn < set.drawn;

async function fetchNewest(doc, set) {
  const link = doc.ofSet;
  if (!isNewer(set, link)) {
    return;
  }

  const [next, colours] = await Promise.all([bufferFromUrl(pictureAddress(set, link.picture)), coloursOf(set)]);
  await untilHandIsUp();
  const isWhole = !link.base || link.edition !== set.edition;
  const isUnsent = !isWhole && hasUnsent(doc);
  link.colours = colours;
  (isWhole ? takeWhole : takeIn)(doc, next);
  Object.assign(link, { edition: set.edition, drawn: set.drawn, base: next, version: isUnsent ? null : doc.version });
  noteSaved(doc);
}

// A stroke the set refuses goes away again. When no answer comes at all it stays, and is sent once more.
async function post(doc, body) {
  const link = doc.ofSet;
  let reply;
  try {
    reply = await fetch('/api/tiles/polish', { method: 'POST', body: JSON.stringify(body) });
  } catch {
    setTimeout(() => {
      Object.assign(link, { version: null, by: body.by });
      changed();
    }, TRY_AGAIN);
    throw new Error('Pixelize does not answer. What you drew is sent when it is back.');
  }

  try {
    return await answer(reply);
  } catch (error) {
    show(doc, copyBuffer(link.base));
    link.version = doc.version;
    changed();
    throw error;
  }
}

async function send(doc) {
  const link = doc.ofSet;
  if (!link.base || !hasUnsent(doc)) {
    return;
  }

  await untilHandIsUp();
  if (!isSameSize(link.base, doc.pixels)) {
    letGo(doc, 'it no longer has the size of its tiles.');

    return;
  }

  const [now, by] = [copyBuffer(doc.pixels), link.by];
  Object.assign(link, { version: doc.version, by: '' });
  const pixels = drawnSince(link.base, now);
  if (!pixels.length) {
    return;
  }

  const set = await post(doc, { set: link.set, edition: link.edition, picture: link.picture, pixels, by });
  link.base = now;
  if (set.missed) {
    showToast(NO_TILE);
  }

  // When this fails, the next news of the set brings it.
  await fetchNewest(doc, set).catch(() => {});
}

export const sendInTurn = (doc) => inTurn(doc, () => send(doc)).catch((error) => showToast(error.message, 'error'));

// For an agent, that waits until its strokes are on the tiles and reads a refusal itself.
export async function sendFor(doc, agent) {
  if (doc.ofSet) {
    doc.ofSet.by = agent ?? '';
    await inTurn(doc, () => send(doc));
  }
}

export const fetchInTurn = (doc, set) => inTurn(doc, () => fetchNewest(doc, set)).catch(() => {});
