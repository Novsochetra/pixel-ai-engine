import { guessGrid, inkOf, isDrawn, isSameSpot, stripsOf } from './grid.js';
import { toPixel } from '../view.js';

// A picture opened as frames has a `sheet`: its grid, the row it shows ('all' for every row) and the
// frame in it. The pixels stay one sheet, so undo, export and Claude work on it as before.

export const foundGrid = (doc) => guessGrid(inkOf(doc.pixels));

// A cut that was typed, or that grew by added frames, is used again: a guess could miss it.
function lastGrid({ closed, pixels }) {
  return closed && closed.width === pixels.width && closed.height === pixels.height ? closed.grid : null;
}

export function openSheet(doc, grid = lastGrid(doc) ?? foundGrid(doc)) {
  const previous = doc.sheet?.grid;
  if (previous?.keepEmpty && previous.columns === grid.columns && previous.rows === grid.rows) {
    grid = { ...previous, ...grid };
  }
  doc.sheet = { grid, row: 'all', index: 0, strips: null, version: null };
  const [first] = stripsIn(doc);
  doc.sheet.row = first.row;
  doc.selection = null;
  doc.view = null;
}

export function closeSheet(doc) {
  doc.closed = { grid: doc.sheet.grid, width: doc.pixels.width, height: doc.pixels.height };
  doc.sheet = null;
  doc.selection = null;
  doc.view = null;
}

function framesIn({ strips, row }) {
  const strip = strips.find((one) => one.row === row);

  return strip ? strip.frames : strips.flatMap(({ frames }) => frames);
}

const indexIn = (sheet) => Math.min(sheet.index, framesIn(sheet).length - 1);

// Drawing can fill an empty frame or clear the last one, so the frames are found again after a
// change. The one that shows stays when it is cleared, or the next paste would land on another.
function findFrames(doc) {
  const { sheet } = doc;
  const held = sheet.strips && framesIn(sheet)[indexIn(sheet)];
  const map = inkOf(doc.pixels);
  sheet.strips = stripsOf(map, sheet.grid, held);
  sheet.version = doc.version;
  sheet.isHeld = Boolean(held) && !isDrawn(map, held);
  const index = held ? framesIn(sheet).findIndex((frame) => isSameSpot(frame, held)) : -1;
  sheet.index = index < 0 ? sheet.index : index;
}

export function stripsIn(doc) {
  if (doc.sheet.version !== doc.version) {
    findFrames(doc);
  }

  return doc.sheet.strips;
}

export function framesOf(doc) {
  stripsIn(doc);

  return framesIn(doc.sheet);
}

export const frameIndex = (doc) => Math.min(doc.sheet.index, framesOf(doc).length - 1);

// A selection stays behind with its frame: come back to, it would take the arrow keys by surprise.
export function showFrame(doc, index) {
  doc.sheet.index = index;
  doc.selection = null;
  if (doc.sheet.isHeld) {
    findFrames(doc);
  }
}

// The part of the picture on the canvas: one frame, or all of it. The view places this part.
export function shownRect(doc) {
  return doc.sheet ? framesOf(doc)[frameIndex(doc)] : { x: 0, y: 0, width: doc.pixels.width, height: doc.pixels.height };
}

// A picture may change its size while its frames do not, and the zoom stays then.
export function keepView(doc, change) {
  const before = shownRect(doc);
  change();
  const after = shownRect(doc);
  doc.view = before.width === after.width && before.height === after.height ? doc.view : null;
}

export const placeOf = ({ sheet }) => (sheet ? { grid: sheet.grid, row: sheet.row, index: sheet.index } : null);

// For pixels of another size, which the cut that shows now does not fit.
export function goBackTo(doc, place) {
  if (doc.sheet && place) {
    doc.sheet = { ...doc.sheet, ...place, strips: null, version: null };
  } else if (doc.sheet) {
    openSheet(doc);
  }
}

export function pixelAt(doc, point) {
  const { x, y } = toPixel(doc.view, point.x, point.y);
  const shown = shownRect(doc);

  return { x: x + shown.x, y: y + shown.y };
}

export const within = (rect, x, y) => x >= rect.x && y >= rect.y && x < rect.x + rect.width && y < rect.y + rect.height;

export function chooseRow(doc, row) {
  doc.sheet.row = row;
  showFrame(doc, 0);
}

export function stepFrame(doc, by) {
  const { length } = framesOf(doc);
  showFrame(doc, (frameIndex(doc) + by + length) % length);
}

export function chooseFrameAt(doc, x, y) {
  const strip = stripsIn(doc).find(({ frames }) => frames.some((frame) => within(frame, x, y)));
  if (!strip) {
    return;
  }

  doc.sheet.row = doc.sheet.row === 'all' ? 'all' : strip.row;
  showFrame(doc, framesOf(doc).findIndex((frame) => within(frame, x, y)));
}
