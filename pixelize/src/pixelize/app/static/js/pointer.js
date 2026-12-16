import { hexOf } from './colour.js';
import { touched } from './documents.js';
import { byId } from './dom.js';
import { activeDoc, changed, state, update } from './store.js';
import { beginStroke, continueStroke } from './tools.js';
import { toPixel, zoomAround, zoomIn, zoomOut } from './view.js';

const canvas = byId('canvas');
const stage = byId('stage');
let gesture = null;
let spaceHeld = false;

const local = (event) => {
  const bounds = canvas.getBoundingClientRect();

  return { x: event.clientX - bounds.left, y: event.clientY - bounds.top };
};

function nearSplit(doc, point) {
  const lineX = doc.view.x + doc.pixels.width * doc.view.zoom * state.split;

  return state.mode === 'split' && Math.abs(point.x - lineX) < 8;
}

// Drawing on the original would change pixels nobody can see, so the tools paint only on pixel art.
function onPixelArt(doc, point) {
  if (state.mode === 'original') {
    return false;
  }

  return state.mode === 'pixel' || point.x > doc.view.x + doc.pixels.width * doc.view.zoom * state.split;
}

function startGesture(event, doc, point) {
  if (event.button === 1 || state.tool === 'hand' || spaceHeld) {
    return { kind: 'pan', last: point };
  }

  if (nearSplit(doc, point)) {
    return { kind: 'split' };
  }

  if (!onPixelArt(doc, point)) {
    return null;
  }

  const pixel = toPixel(doc.view, point.x, point.y);
  const done = beginStroke(doc, state.tool, pixel, state.colour);
  if (done.picked) {
    byId('colour').value = hexOf(done.picked);
    update({ colour: [...done.picked.slice(0, 3), 255] });
  }

  if (done.changed) {
    touched(doc);
  }

  return { kind: 'paint', last: pixel };
}

function moveGesture(doc, point) {
  if (gesture.kind === 'pan') {
    doc.view = { ...doc.view, x: doc.view.x + point.x - gesture.last.x, y: doc.view.y + point.y - gesture.last.y };
    gesture.last = point;
  } else if (gesture.kind === 'split') {
    const width = doc.pixels.width * doc.view.zoom;
    state.split = Math.min(1, Math.max(0, (point.x - doc.view.x) / width));
  } else {
    const pixel = toPixel(doc.view, point.x, point.y);
    if (continueStroke(doc, state.tool, gesture.last, pixel, state.colour).changed) {
      doc.layer = null;
    }

    gesture.last = pixel;
  }
}

function onDown(event) {
  const doc = activeDoc();
  if (!doc?.pixels || !doc.view) {
    return;
  }

  canvas.setPointerCapture(event.pointerId);
  gesture = startGesture(event, doc, local(event));
  stage.dataset.panning = String(gesture?.kind === 'pan');
}

function onMove(event) {
  const doc = activeDoc();
  if (!doc?.pixels || !doc.view) {
    return;
  }

  const point = local(event);
  state.hover = toPixel(doc.view, point.x, point.y);
  if (gesture) {
    moveGesture(doc, point);
  }

  changed();
}

function onUp() {
  const doc = activeDoc();
  if (gesture?.kind === 'paint' && doc) {
    touched(doc);
  }

  gesture = null;
  stage.dataset.panning = 'false';
}

function onWheel(event) {
  const doc = activeDoc();
  if (!doc?.view) {
    return;
  }

  event.preventDefault();
  const point = local(event);
  const zoom = event.deltaY < 0 ? zoomIn(doc.view.zoom) : zoomOut(doc.view.zoom);
  doc.view = zoomAround(doc.view, zoom, point.x, point.y);
  changed();
}

export function setSpace(held) {
  spaceHeld = held;
  stage.dataset.panning = String(held);
}

export function listenToPointer() {
  canvas.addEventListener('pointerdown', onDown);
  canvas.addEventListener('pointermove', onMove);
  canvas.addEventListener('pointerup', onUp);
  canvas.addEventListener('pointerleave', () => update({ hover: null }));
  canvas.addEventListener('wheel', onWheel, { passive: false });
}
