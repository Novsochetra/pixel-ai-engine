import { answer } from './api.js';
import { settle } from './changes.js';
import { createHistory } from './history.js';
import { copyBuffer } from './pixels.js';
import { selectionOf } from './select/selection.js';
import { changed, state } from './store.js';
import { isSameSize, merged, reviseWith } from './tiles/touches.js';
import { showToast } from './toast.js';

// A tab whose picture lives on the server too, in a tile set (`ofSet`) or in a scene (`ofScene`), where the user and
// agents change it at once. Each link has the picture as the server last had it, `base`, and the doc's `version` when
// that was looked at.

const LOOK_AGAIN = 40;
const TRY_AGAIN = 3000;

export async function untilHandIsUp() {
  while (state.isDrawing) {
    await new Promise((resolve) => setTimeout(resolve, LOOK_AGAIN));
  }
}

// One thing at a time for each tab, so a picture from before a stroke never lands on it.
export function inTurn(doc, kind, task) {
  const turn = (doc[kind].work ?? Promise.resolve()).then(() => doc[kind] && task());
  doc[kind].work = turn.catch(() => {});

  return turn;
}

export function show(doc, pixels) {
  const selection = selectionOf(doc);
  doc.pixels = pixels;
  settle(doc, selection);
}

export function letGo(doc, kind, reason) {
  doc[kind] = null;
  showToast(`${doc.name} is a picture of its own now: ${reason}`);
  changed();
}

export function takeWhole(doc, next) {
  doc.view = isSameSize(doc.pixels, next) ? doc.view : null;
  doc.history = createHistory();
  doc.before = null;
  show(doc, copyBuffer(next));
}

export function takeIn(doc, base, next) {
  doc.history.revise(reviseWith(base, next));
  show(doc, merged({ base, now: doc.pixels, next }));
}

// What the server keeps is saved, so the agent that opened the tab may close it.
export function noteSaved(doc) {
  if (doc.opened) {
    doc.opened.saved = doc.version;
  }
}

export const isUnsent = (doc, link) => Boolean(link?.base) && link.version !== doc.version;

// A stroke the server refuses goes away again. When no answer comes at all it stays, and is sent once more.
export async function postStroke(doc, link, { address, body, by }) {
  let reply;
  try {
    reply = await fetch(address, { method: 'POST', body: JSON.stringify(body) });
  } catch {
    setTimeout(() => {
      Object.assign(link, { version: null, by });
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

// After what drew has run to its end: an agent's stroke is then sent in its own name.
export function sendsSoon(hasUnsent, sendInTurn) {
  let isWaiting = false;

  return () => {
    if (isWaiting || state.isDrawing || !state.docs.some(hasUnsent)) {
      return;
    }

    isWaiting = true;
    setTimeout(() => {
      isWaiting = false;
      state.docs.filter(hasUnsent).forEach(sendInTurn);
    });
  };
}
