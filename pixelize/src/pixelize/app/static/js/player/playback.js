import { remember, touched } from '../changes.js';
import { moveArea } from '../pixels.js';
import { activeDoc, changed, state, update } from '../store.js';
import { showToast } from '../toast.js';
import { addFrame } from './add-frame.js';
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

export function addFrameAfter() {
  const doc = activeDoc();
  if (!doc?.sheet) {
    return;
  }

  pause();
  if (!addFrame(doc)) {
    showToast('The sheet is as wide as it can be', 'error');
  }
}

// Moves what is drawn in the frame, not the frame: this is how a jump between two frames is mended.
export function nudgeFrame(x, y) {
  const doc = activeDoc();
  if (!doc?.sheet) {
    return;
  }

  pause();
  remember(doc);
  moveArea(doc.pixels, shownRect(doc), x, y);
  touched(doc);
}
