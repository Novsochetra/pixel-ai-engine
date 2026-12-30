import { makeBuffer } from '../pixels.js';
import { cellAt, inkOf, stripsOf } from '../player/grid.js';

const MAX_WIDTH = 16384;
const MAX_PIXELS = 40_000_000;

export function frameGrid(pixels, { columns, rows, column, row = 1 }) {
  const valid = [columns, rows, column, row].every((value) => Number.isInteger(value) && value > 0);
  if (!valid || column > columns || row > rows || pixels.width % columns || pixels.height % rows) {
    throw new Error('Give a frame inside a grid that divides the picture evenly.');
  }

  return { grid: { columns, rows }, column: column - 1, row: row - 1 };
}

export function partOf(pixels, rect) {
  const part = makeBuffer(rect.width, rect.height);
  for (let y = 0; y < rect.height; y += 1) {
    const start = ((rect.y + y) * pixels.width + rect.x) * 4;
    part.data.set(pixels.data.subarray(start, start + rect.width * 4), y * rect.width * 4);
  }

  return part;
}

export function putPart(pixels, part, rect) {
  for (let y = 0; y < rect.height; y += 1) {
    const start = y * rect.width * 4;
    pixels.data.set(part.data.subarray(start, start + rect.width * 4), ((rect.y + y) * pixels.width + rect.x) * 4);
  }
}

export function showCell(doc, { grid, column, row }) {
  const held = cellAt(doc.pixels, grid, column, row);
  const strips = stripsOf(inkOf(doc.pixels), grid, held);
  doc.sheet = { grid, row, index: column, strips, version: doc.version, isHeld: true };
  doc.selection = null;
  doc.view = null;
}

export function duplicateCell(pixels, { grid, column, row }) {
  const cellWidth = pixels.width / grid.columns;
  const nextGrid = { ...grid, columns: grid.columns + 1 };
  const width = cellWidth * nextGrid.columns;
  if (width > MAX_WIDTH || width * pixels.height > MAX_PIXELS) {
    throw new Error('The expanded sheet would be too large.');
  }

  const expanded = makeBuffer(width, pixels.height);
  for (let y = 0; y < grid.rows; y += 1) {
    for (let x = 0; x < nextGrid.columns; x += 1) {
      const source = y === row && x > column ? x - 1 : x;
      if (source >= grid.columns) {
        continue;
      }

      const part = partOf(pixels, cellAt(pixels, grid, source, y));
      putPart(expanded, part, cellAt(expanded, nextGrid, x, y));
    }
  }

  return { pixels: expanded, frame: { grid: nextGrid, column: column + 1, row } };
}
