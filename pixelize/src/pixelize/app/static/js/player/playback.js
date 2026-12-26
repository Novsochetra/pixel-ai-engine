import { touched } from '../documents.js';
import { moveArea } from '../pixels.js';
import { activeDoc, changed, state, update } from '../store.js';
import { closeSheet, openSheet, shownRect, stepFrame } from './sheet.js';

let timer = 0;

// Says whether anything was playing.
export function pause() {
  const { playing } = state;
  clearTimeout(timer);
  if (playing) {
    update({ playing: false });
  }

  return playing;
}

// The speed is read before each frame, so it can change while the frames play.
function playOn() {
  timer = setTimeout(() => {
    const doc = activeDoc();
    if (!doc?.sheet) {
      pause();

      return;
    }

    playOn();
    stepFrame(doc, 1);
    changed();
  }, 1000 / state.fps);
}

export function togglePlay() {
  if (state.playing) {
    pause();
  } else if (activeDoc()?.sheet) {
    playOn();
    update({ playing: true });
  }
}

export function goFrame(by) {
  const doc = activeDoc();
  if (doc?.sheet) {
    pause();
    stepFrame(doc, by);
    changed();
  }
}

export function toggleFrames() {
  const doc = activeDoc();
  if (!doc?.pixels) {
    return;
  }

  pause();
  if (doc.sheet) {
    closeSheet(doc);
  } else {
    openSheet(doc);
  }

  changed();
}

// Moves what is drawn in the frame, not the frame: this is how a jump between two frames is mended.
export function nudgeFrame(x, y) {
  const doc = activeDoc();
  if (!doc?.sheet) {
    return;
  }

  pause();
  doc.history.record(doc.pixels);
  moveArea(doc.pixels, shownRect(doc), x, y);
  touched(doc);
}
