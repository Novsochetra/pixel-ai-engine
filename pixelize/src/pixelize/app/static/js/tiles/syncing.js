import { bufferFromUrl } from '../decode.js';
import { inTurn, letGo, noteSaved, postStroke, takeIn, takeWhole, untilHandIsUp } from '../linked-doc.js';
import { copyBuffer, paletteOf } from '../pixels.js';
import { showToast } from '../toast.js';
import { hasUnsent } from './linked.js';
import { pictureAddress } from './requests.js';
import { drawnSince, isSameSize } from './touches.js';

// Between a tile picture in the editor and its set: each stroke goes there, and what changed there comes back.

const NO_TILE = 'Air, water and the wall behind are no tile, so nothing changed there.';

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
  if (isWhole) {
    takeWhole(doc, next);
  } else {
    takeIn(doc, link.base, next);
  }

  Object.assign(link, { edition: set.edition, drawn: set.drawn, base: next, version: isUnsent ? null : doc.version });
  noteSaved(doc);
}

async function send(doc) {
  const link = doc.ofSet;
  if (!link.base || !hasUnsent(doc)) {
    return;
  }

  await untilHandIsUp();
  if (!isSameSize(link.base, doc.pixels)) {
    letGo(doc, 'ofSet', 'it no longer has the size of its tiles.');

    return;
  }

  const [now, by] = [copyBuffer(doc.pixels), link.by];
  Object.assign(link, { version: doc.version, by: '' });
  const pixels = drawnSince(link.base, now);
  if (!pixels.length) {
    return;
  }

  const set = await postStroke(doc, link, { address: '/api/tiles/polish', by, body: { set: link.set, edition: link.edition, picture: link.picture, pixels, by } });
  link.base = now;
  if (set.missed) {
    showToast(NO_TILE);
  }

  // When this fails, the next news of the set brings it.
  await fetchNewest(doc, set).catch(() => {});
}

export const sendInTurn = (doc) => inTurn(doc, 'ofSet', () => send(doc)).catch((error) => showToast(error.message, 'error'));

// For an agent, that waits until its strokes are on the tiles and reads a refusal itself.
export async function sendFor(doc, agent) {
  if (doc.ofSet) {
    doc.ofSet.by = agent ?? '';
    await inTurn(doc, 'ofSet', () => send(doc));
  }
}

export const fetchInTurn = (doc, set) => inTurn(doc, 'ofSet', () => fetchNewest(doc, set)).catch(() => {});
