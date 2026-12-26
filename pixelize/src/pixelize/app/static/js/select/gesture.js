import { refreshLayer } from '../decode.js';
import { remember, settle, takeBack } from '../changes.js';
import { within } from '../player/sheet.js';
import { duplicated, lifted, movedArea, placed, selectArea, selectionOf } from './selection.js';
import { isSameArea, overlapOf, unionOf } from './part.js';

// Dragging with the Select tool: a press on the selection moves it, any other draws a new one.

export function beginSelect(doc, pixel, isCopy) {
  const before = selectionOf(doc);
  if (before && within(before.area, pixel.x, pixel.y)) {
    return { kind: 'part', start: pixel, before, isCopy, version: doc.version, selection: doc.selection };
  }

  doc.selection = null;

  return { kind: 'marquee', start: pixel, before };
}

function areaBetween(one, other) {
  return {
    x: Math.min(one.x, other.x),
    y: Math.min(one.y, other.y),
    width: Math.abs(one.x - other.x) + 1,
    height: Math.abs(one.y - other.y) + 1,
  };
}

// A hand shakes a little within one pixel, which is still a click.
function dragMarquee(doc, gesture, pixel) {
  gesture.isDragged ||= pixel.x !== gesture.start.x || pixel.y !== gesture.start.y;
  if (gesture.isDragged) {
    selectArea(doc, areaBetween(gesture.start, pixel));
  }
}

function refresh(doc, { from, to }, frame) {
  const areas = overlapOf(from, to) ? [unionOf(from, to)] : [from, to];
  for (const area of areas.map((area) => overlapOf(area, frame))) {
    if (doc.layer && area) {
      refreshLayer(doc.layer, doc.pixels, area);
    }
  }
}

// A key, an agent or an undo can change the picture or the selection in the middle of a drag; the
// drag then ends there.
const isBroken = (doc, gesture) => doc.version !== gesture.version || doc.selection !== gesture.selection;

function dragPart(doc, gesture, pixel) {
  if (isBroken(doc, gesture)) {
    return;
  }

  const { before, start } = gesture;
  const area = movedArea(before, pixel.x - start.x, pixel.y - start.y);
  if (isSameArea(area, selectionOf(doc).area)) {
    return;
  }

  if (!gesture.recorded) {
    remember(doc);
    gesture.recorded = true;
    doc.selection = gesture.isCopy ? duplicated(doc, before) : lifted(doc, before);
  }

  const from = doc.selection.area;
  doc.selection = { ...placed(doc, doc.selection, area), version: doc.version, isNudged: false };
  gesture.selection = doc.selection;
  refresh(doc, { from, to: area }, before.frame);
}

export function dragSelect(doc, gesture, pixel) {
  if (gesture.kind === 'marquee') {
    dragMarquee(doc, gesture, pixel);
  } else {
    dragPart(doc, gesture, pixel);
  }
}

export function cancelSelect(doc, gesture) {
  if (gesture.kind === 'marquee') {
    doc.selection = gesture.before;
  } else if (gesture.recorded && doc.version === gesture.version) {
    takeBack(doc, gesture.version);
  }
}

export function endSelect(doc, gesture) {
  if (gesture.kind === 'marquee' || !gesture.recorded || doc.version !== gesture.version) {
    return;
  }

  // Dragged back to where it was: no step of undo for it.
  if (!isBroken(doc, gesture) && isSameArea(doc.selection.area, gesture.before.area)) {
    cancelSelect(doc, gesture);
  } else {
    settle(doc, doc.selection);
  }
}
