import { takeBack, touched } from './changes.js';
import { pickedColour } from './colour.js';
import { refreshLayer } from './decode.js';
import { line } from './pixels.js';
import { pixelAt, shownRect } from './player/sheet.js';
import { beginSelect, cancelSelect, dragSelect, endSelect } from './select/gesture.js';
import { nearSplit, onPixelArt } from './split.js';
import { changed, state, update } from './store.js';
import { landing } from './tiles.js';
import { beginStroke, continueStroke, drawsLines } from './tools.js';

// What a press on the canvas becomes until it is let go: a pan, the split line, a stroke or a
// selection. It keeps its own picture, as an agent can open another one in the middle of it.

const isSelect = ({ kind }) => kind === 'part' || kind === 'marquee';

function startStroke(event, doc, pixel) {
  const { version } = doc;
  // The right button draws, fills and picks with the second colour.
  const slot = event.button === 2 ? 'second' : 'colour';
  const done = beginStroke(doc, state.tool, pixel, state[slot]);
  if (done.picked) {
    update({ [slot]: pickedColour(done.picked) });
  }

  if (done.changed) {
    touched(doc);
  }

  return { kind: 'paint', last: pixel, recorded: done.recorded, colour: state[slot], version };
}

function gestureAt(event, doc, point) {
  // A finger is wider than the line, so it grabs the line from further away.
  if (nearSplit(doc, point, event.pointerType === 'touch' ? 22 : 8)) {
    return { kind: 'split' };
  }

  if (!onPixelArt(doc, point)) {
    return null;
  }

  const pixel = pixelAt(doc, point);

  return state.tool === 'select' ? beginSelect(doc, pixel, event.altKey) : startStroke(event, doc, pixel);
}

export function startGesture(event, doc, { point, isPan }) {
  const gesture = isPan ? { kind: 'pan', last: point } : gestureAt(event, doc, point);
  changed();

  return gesture && { ...gesture, doc };
}

function pan(gesture, point) {
  const { doc, last } = gesture;
  doc.view = { ...doc.view, x: doc.view.x + point.x - last.x, y: doc.view.y + point.y - last.y };
  gesture.last = point;
}

function moveSplit({ doc }, point) {
  const width = shownRect(doc).width * doc.view.zoom;
  state.split = Math.min(1, Math.max(0, (point.x - doc.view.x) / width));
}

// A press beside the picture has drawn nothing yet, so the stroke, and its undo step, begin inside.
function enterStroke(gesture, pixel) {
  const { doc, last, colour } = gesture;
  const entry = line(last.x, last.y, pixel.x, pixel.y).find(([x, y]) => landing(doc, x, y));
  if (entry && drawsLines(state.tool)) {
    gesture.recorded = beginStroke(doc, state.tool, { x: entry[0], y: entry[1] }, colour).recorded;
    continueStroke(doc, state.tool, last, pixel, colour);
    doc.layer = null;
  }
}

function moveStroke(gesture, point) {
  const { doc, last, colour } = gesture;
  const pixel = pixelAt(doc, point);
  if (!gesture.recorded) {
    enterStroke(gesture, pixel);
    gesture.last = pixel;

    return;
  }

  if (continueStroke(doc, state.tool, last, pixel, colour).changed && doc.layer) {
    refreshLayer(doc.layer, doc.pixels, shownRect(doc));
  }

  gesture.last = pixel;
}

export function moveGesture(gesture, point) {
  const { kind, doc } = gesture;
  const moves = { pan, split: moveSplit, paint: moveStroke };
  if (isSelect(gesture)) {
    dragSelect(doc, gesture, pixelAt(doc, point));
  } else {
    moves[kind]?.(gesture, point);
  }
}

export function endGesture(gesture) {
  if (isSelect(gesture)) {
    endSelect(gesture.doc, gesture);
  } else if (gesture.kind === 'paint' && gesture.recorded) {
    touched(gesture.doc);
  }
}

// The first finger of a pinch may already have drawn: that is taken back.
export function cancelGesture(gesture) {
  if (isSelect(gesture)) {
    cancelSelect(gesture.doc, gesture);
  } else if (gesture.recorded) {
    takeBack(gesture.doc, gesture.version);
  }
}
