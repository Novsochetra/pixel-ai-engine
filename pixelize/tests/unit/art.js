import { createHistory } from '../../src/pixelize/app/static/js/history.js';
import { colourAt, makeBuffer, paint } from '../../src/pixelize/app/static/js/pixels.js';

// Pictures as text, one letter a pixel, so a test shows what it draws.
const COLOURS = { r: [200, 30, 30, 255], b: [30, 30, 200, 255], g: [30, 200, 30, 255], _: [0, 0, 0, 0] };

export function drawn(rows) {
  const buffer = makeBuffer(rows[0].length, rows.length);
  rows.forEach((row, y) => [...row].forEach((letter, x) => paint(buffer, x, y, COLOURS[letter])));

  return buffer;
}

export function rowsOf(buffer) {
  const letterAt = (x, y) => Object.keys(COLOURS).find((letter) => String(COLOURS[letter]) === String(colourAt(buffer, x, y)));

  return Array.from({ length: buffer.height }, (_, y) => Array.from({ length: buffer.width }, (_, x) => letterAt(x, y)).join(''));
}

export const docOf = (rows, more = {}) => ({
  id: 1, pixels: drawn(rows), history: createHistory(), version: 0, view: { zoom: 1, x: 0, y: 0 }, selection: null, sheet: null, tiled: false, layer: null, ...more,
});

export const sheetOf = (rows, columns) =>
  docOf(rows, { sheet: { grid: { columns, rows: 1 }, row: 0, index: 0, strips: null, version: null } });
