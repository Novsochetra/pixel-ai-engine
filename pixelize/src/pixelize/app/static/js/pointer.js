import { byId, pointOn } from './dom.js';
import { cancelGesture, endGesture, moveGesture, startGesture } from './gestures.js';
import { pause } from './player/playback.js';
import { pixelAt, within } from './player/sheet.js';
import { shownSelection } from './select/selection.js';
import { nearSplit } from './split.js';
import { activeDoc, changed, state, update } from './store.js';
import { listenToWheel, touchDown, touchMove, touchUp } from './zoom-gestures.js';
import { settlePinch, settleView } from './zoom-motion.js';

const canvas = byId('canvas');
const stage = byId('stage');
let gesture = null;
let spaceHeld = false;

const local = (event) => pointOn(canvas, event);

function onDown(event) {
  const doc = activeDoc();
  // Nobody can aim at a frame that is about to change, so the first press only stops it.
  if (!doc?.pixels || !doc.view || pause()) {
    return;
  }

  settleView();
  canvas.setPointerCapture(event.pointerId);
  const point = local(event);
  if (touchDown(event, point, doc.view)) {
    if (gesture) {
      cancelGesture(gesture);
    }

    gesture = { kind: 'pinch', doc };
    state.isDrawing = true;

    return;
  }

  const isPan = event.button === 1 || spaceHeld;
  gesture ??= startGesture(event, doc, { point, isPan });
  state.isDrawing = Boolean(gesture);
  stage.dataset.panning = String(gesture?.kind === 'pan');
}

// The pointer says what a press would do: drag the split line, move the selection, or draw a new one.
function showGrip(event, doc, point) {
  if (nearSplit(doc, point, event)) {
    stage.dataset.grip = 'split';

    return;
  }

  const area = shownSelection()?.area;
  const isOver = area && state.hover && within(area, state.hover.x, state.hover.y);
  stage.dataset.grip = isOver ? (event.altKey ? 'copy' : 'move') : '';
}

function onMove(event) {
  const doc = activeDoc();
  if (!doc?.pixels || !doc.view) {
    return;
  }

  const point = local(event);
  const pinched = touchMove(event, point);
  if (pinched || gesture?.kind === 'pinch') {
    doc.view = pinched ?? doc.view;
    changed();

    return;
  }

  if (gesture && gesture.doc !== doc) {
    finish();
  }

  // A finger has no hover: a mark left where it lifted would look like a stray pixel.
  state.hover = event.pointerType === 'touch' ? null : pixelAt(doc, point);
  if (gesture) {
    moveGesture(gesture, point);
  } else {
    showGrip(event, doc, point);
  }

  changed();
}

function finish() {
  const ended = gesture;
  gesture = null;
  state.isDrawing = false;
  if (ended) {
    endGesture(ended);
  }

  stage.dataset.panning = 'false';
}

function onUp(event) {
  const pinched = touchUp(event);
  const doc = activeDoc();
  if (pinched && doc?.view) {
    settlePinch(doc, pinched);
  }

  finish();
}

export function setSpace(held) {
  spaceHeld = held;
  stage.dataset.panning = String(held);
}

export function listenToPointer() {
  canvas.addEventListener('pointerdown', onDown);
  canvas.addEventListener('pointermove', onMove);
  canvas.addEventListener('pointerup', onUp);
  canvas.addEventListener('pointercancel', onUp);
  canvas.addEventListener('pointerleave', () => update({ hover: null }));
  listenToWheel(canvas, local);
  canvas.addEventListener('contextmenu', (event) => event.preventDefault());
}
