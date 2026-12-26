import { shownRect, within } from './player/sheet.js';
import { state } from './store.js';

// A picture can show repeated 3 by 3, itself in the middle, so the seams of a tile are seen. A tool
// used on a copy draws on the picture itself, at the same place in the tile.

export const REPEATS = 3;

// The original and the split line sit on the one picture, so the copies show only on the pixel art.
export const showsTiles = (doc) => Boolean(doc.tiled) && state.mode === 'pixel';

const around = ({ x, y, width, height }) =>
  ({ x: x - width, y: y - height, width: width * REPEATS, height: height * REPEATS });

const wrapped = (value, start, length) => start + ((value - start + length) % length);

// The pixel of the picture that a tool lands on, or null outside it.
export function landing(doc, x, y) {
  const shown = shownRect(doc);
  if (within(shown, x, y)) {
    return { x, y };
  }

  if (!showsTiles(doc) || !within(around(shown), x, y)) {
    return null;
  }

  return { x: wrapped(x, shown.x, shown.width), y: wrapped(y, shown.y, shown.height) };
}

// Whole screen pixels for each edge: a part of one left over would draw a line between two tiles.
export function tileRects({ x, y, width, height }) {
  const edges = (start, length) => [-1, 0, 1].map((step) => [Math.round(start + step * length), Math.round(start + (step + 1) * length)]);

  return edges(y, height).flatMap(([top, bottom]) =>
    edges(x, width).map(([left, right]) => ({ x: left, y: top, width: right - left, height: bottom - top })));
}
