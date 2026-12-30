import { remember, touched } from '../changes.js';
import { makeBuffer } from '../pixels.js';
import { cellAt, inkOf, isSameSpot, startOf, stripsOf } from './grid.js';
import { frameIndex, keepView, shownRect, stripsIn } from './sheet.js';
import { duplicateTiming } from './timing.js';

// No browser draws a wider canvas.
const WIDEST = 16384;

const wordsOf = ({ width, height, data }) => new Uint32Array(data.buffer, data.byteOffset, width * height);

// Clear, unless the sheet has no clear pixel: then its first one, as inkOf takes that for the background.
function backgroundOf({ data }) {
  for (let at = 3; at < data.length; at += 4) {
    if (!data[at]) {
      return [0, 0, 0, 0];
    }
  }

  return data.subarray(0, 4);
}

function placeInGrid(doc) {
  const shown = shownRect(doc);
  const isShown = (frame) => isSameSpot(frame, shown);
  const { row, frames } = stripsIn(doc).find((strip) => strip.frames.some(isShown));

  return { row, column: frames.findIndex(isShown), isFull: frames.length === doc.sheet.grid.columns };
}

function copyCell(from, to, { grid, row, source, x }) {
  const left = startOf(from.width, grid.columns, source);
  const right = startOf(from.width, grid.columns, source + 1);
  const [old, wider] = [wordsOf(from), wordsOf(to)];
  for (let y = startOf(from.height, grid.rows, row); y < startOf(from.height, grid.rows, row + 1); y += 1) {
    wider.set(old.subarray(y * from.width + left, y * from.width + right), y * to.width + x);
  }
}

// The frames after the copy move one place on. Every cell gets the width of the widest, as a sheet
// that does not divide evenly would lose a line of pixels to rounding.
function withCopy(pixels, grid, { row, column, isFull }) {
  const cellWidth = Math.ceil(pixels.width / grid.columns);
  const columns = grid.columns + Number(isFull);
  const wider = makeBuffer(cellWidth * columns, pixels.height);
  wordsOf(wider).fill(new Uint32Array(Uint8Array.from(backgroundOf(pixels)).buffer)[0]);

  for (let to = 0; to < columns * grid.rows; to += 1) {
    const [toRow, toColumn] = [Math.floor(to / columns), to % columns];
    const source = toRow === row && toColumn > column ? toColumn - 1 : toColumn;
    if (source < grid.columns) {
      copyCell(pixels, wider, { grid, row: toRow, source, x: toColumn * cellWidth });
    }
  }

  return { pixels: wider, grid: { ...grid, columns } };
}

// Puts a copy of the frame that shows right after it, and shows the copy. Says whether there was room.
export function addFrame(doc) {
  const place = placeInGrid(doc);
  const { pixels, grid } = withCopy(doc.pixels, doc.sheet.grid, place);
  if (pixels.width > WIDEST) {
    return false;
  }

  remember(doc);
  duplicateTiming(doc, doc.sheet.grid, grid, place.column, place.row);
  const index = frameIndex(doc) + 1;
  const copy = cellAt(pixels, grid, place.column + 1, place.row);
  keepView(doc, () => {
    doc.pixels = pixels;
    doc.selection = null;
    // Held from the start, as the copy of an empty frame is empty too, and would be left out.
    doc.sheet = { ...doc.sheet, grid, index, strips: stripsOf(inkOf(pixels), grid, copy), version: null };
  });
  touched(doc);

  return true;
}
