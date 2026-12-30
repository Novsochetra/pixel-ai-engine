import { goBackTo, keepView, placeOf } from './player/sheet.js';
import { selectionOf } from './select/selection.js';
import { activeDoc, changed } from './store.js';

// Every change to a picture's pixels: one step of undo before it, and what is drawn from them after.

// Undo brings back the selection with the pixels, so a part moved by mistake can be moved again.
const shownIn = (doc) => ({ selection: selectionOf(doc), place: placeOf(doc), timing: doc.frameTiming ?? null });

export const remember = (doc) => doc.history.record(doc.pixels, shownIn(doc));

// The pixels changed: what is drawn from them is made again when next needed.
export function touched(doc) {
  doc.layer = null;
  doc.palette = null;
  doc.version += 1;
  changed();
}

// The selection was made with these pixels, so it stays good for them.
export function settle(doc, selection) {
  doc.selection = selection && { ...selection, version: doc.version + 1 };
  touched(doc);
}

function restore(doc, { selection, place, timing, ...pixels }) {
  doc.frameTiming = timing ?? null;
  const resized = pixels.width !== doc.pixels.width || pixels.height !== doc.pixels.height;
  if (resized) {
    keepView(doc, () => {
      doc.pixels = pixels;
      goBackTo(doc, place);
    });
  }

  doc.pixels = pixels;
  settle(doc, selection && { ...selection, isNudged: false });
}

// A drag that turns out to be a pinch leaves no step, to undo or to redo. The pixels are again those
// of `version`, so a picture that was live then still is.
export function takeBack(doc, version) {
  const step = doc.history.cancel();
  if (!step) {
    return;
  }

  if (doc.live?.version === version) {
    doc.live.version = doc.version + 1;
  }

  restore(doc, step);
}

export function stepDoc(doc, move) {
  const step = doc?.pixels && doc.history[move](doc.pixels, shownIn(doc));
  if (!step) {
    return false;
  }

  restore(doc, step);

  return true;
}

export const undo = () => stepDoc(activeDoc(), 'undo');

export const redo = () => stepDoc(activeDoc(), 'redo');
