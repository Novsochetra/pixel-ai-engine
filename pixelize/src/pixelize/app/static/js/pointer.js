import { pickedColour } from './colour.js';
import { refreshLayer } from './decode.js';
import { touched } from './documents.js';
import { byId, pointOn } from './dom.js';
import { pause } from './player/playback.js';
import { pixelAt, shownRect } from './player/sheet.js';
import { nearSplit, onPixelArt } from './split.js';
import { activeDoc, changed, state, update } from './store.js';
import { beginStroke, continueStroke } from './tools.js';
import { listenToWheel, touchDown, touchMove, touchUp } from './zoom-gestures.js';
import { settlePinch, settleView } from './zoom-motion.js';

const canvas = byId('canvas');
const stage = byId('stage');
let gesture = null;
let spaceHeld = false;

const local = (event) => pointOn(canvas, event);

function startGesture(event, doc, point) {
  if (event.button === 1 || state.tool === 'hand' || spaceHeld) {
    return { kind: 'pan', last: point };
  }

  // A finger is wider than the line, so it grabs the line from further away.
  if (nearSplit(doc, point, event.pointerType === 'touch' ? 22 : 8)) {
    return { kind: 'split' };
  }

  if (!onPixelArt(doc, point)) {
    return null;
  }

  // The right button draws, fills and picks with the second colour.
  const slot = event.button === 2 ? 'second' : 'colour';
  const pixel = pixelAt(doc, point);
  const done = beginStroke(doc, state.tool, pixel, state[slot]);
  if (done.picked) {
    update({ [slot]: pickedColour(done.picked) });
  }

  if (done.changed) {
    touched(doc);
  }

  return { kind: 'paint', last: pixel, recorded: done.recorded, colour: state[slot] };
}

function moveGesture(doc, point) {
  if (gesture.kind === 'pan') {
    doc.view = { ...doc.view, x: doc.view.x + point.x - gesture.last.x, y: doc.view.y + point.y - gesture.last.y };
    gesture.last = point;
  } else if (gesture.kind === 'split') {
    const width = shownRect(doc).width * doc.view.zoom;
    state.split = Math.min(1, Math.max(0, (point.x - doc.view.x) / width));
  } else {
    const pixel = pixelAt(doc, point);
    if (continueStroke(doc, state.tool, gesture.last, pixel, gesture.colour).changed && doc.layer) {
      refreshLayer(doc.layer, doc.pixels, shownRect(doc));
    }

    gesture.last = pixel;
  }
}

// The first finger of a pinch may already have drawn: that dot is taken back.
function startPinch(doc) {
  if (gesture?.recorded) {
    doc.pixels = doc.history.cancel();
    touched(doc);
  }

  gesture = { kind: 'pinch' };
}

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
    startPinch(doc);

    return;
  }

  gesture ??= startGesture(event, doc, point);
  stage.dataset.panning = String(gesture?.kind === 'pan');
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

  // A finger has no hover: a mark left where it lifted would look like a stray pixel.
  state.hover = event.pointerType === 'touch' ? null : pixelAt(doc, point);
  if (gesture) {
    moveGesture(doc, point);
  }

  changed();
}

function onUp(event) {
  const pinched = touchUp(event);
  const doc = activeDoc();
  if (pinched && doc?.view) {
    settlePinch(doc, pinched);
  }

  if (gesture?.kind === 'paint' && doc) {
    touched(doc);
  }

  gesture = null;
  stage.dataset.panning = 'false';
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
