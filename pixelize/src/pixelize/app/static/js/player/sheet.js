import { guessGrid, inkOf, stripsOf } from './grid.js';
import { toPixel } from '../view.js';

// A picture opened as frames has a `sheet`: its grid, the row it shows ('all' for every row) and the
// frame in it. The pixels stay one sheet, so undo, export and Claude work on it as before.

export function openSheet(doc, grid = guessGrid(inkOf(doc.pixels))) {
  doc.sheet = { grid, row: 'all', index: 0, strips: null, version: null };
  const [first] = stripsIn(doc);
  doc.sheet.row = first.row;
  doc.view = null;
}

export function closeSheet(doc) {
  doc.sheet = null;
  doc.view = null;
}

// Drawing can fill an empty frame or clear the last one, so the frames are found again after a change.
export function stripsIn(doc) {
  const { sheet } = doc;
  if (sheet.version !== doc.version) {
    sheet.strips = stripsOf(inkOf(doc.pixels), sheet.grid);
    sheet.version = doc.version;
  }

  return sheet.strips;
}

export function framesOf(doc) {
  const strips = stripsIn(doc);
  const strip = strips.find(({ row }) => row === doc.sheet.row);

  return strip ? strip.frames : strips.flatMap(({ frames }) => frames);
}

export const frameIndex = (doc) => Math.min(doc.sheet.index, framesOf(doc).length - 1);

// The part of the picture on the canvas: one frame, or all of it. The view places this part.
export function shownRect(doc) {
  return doc.sheet ? framesOf(doc)[frameIndex(doc)] : { x: 0, y: 0, width: doc.pixels.width, height: doc.pixels.height };
}

export function pixelAt(doc, point) {
  const { x, y } = toPixel(doc.view, point.x, point.y);
  const shown = shownRect(doc);

  return { x: x + shown.x, y: y + shown.y };
}

export const within = (rect, x, y) => x >= rect.x && y >= rect.y && x < rect.x + rect.width && y < rect.y + rect.height;

export function chooseRow(doc, row) {
  doc.sheet.row = row;
  doc.sheet.index = 0;
}

export function stepFrame(doc, by) {
  const { length } = framesOf(doc);
  doc.sheet.index = (frameIndex(doc) + by + length) % length;
}

export function chooseFrameAt(doc, x, y) {
  const strip = stripsIn(doc).find(({ frames }) => frames.some((frame) => within(frame, x, y)));
  if (!strip) {
    return;
  }

  doc.sheet.row = doc.sheet.row === 'all' ? 'all' : strip.row;
  doc.sheet.index = framesOf(doc).findIndex((frame) => within(frame, x, y));
}
