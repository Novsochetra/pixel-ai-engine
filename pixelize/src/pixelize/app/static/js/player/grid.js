// Finds the frames in a sheet: pictures of one size in columns and rows, with nothing drawn between.

const SMALLEST_FRAME = 8;
const MOST_UNEVEN = 24;
// An attack may reach over its frame's edge, so a cut may carry this share of an average line's ink.
const INK_ON_CUTS = 0.1;
// A cut through the empty side of each frame leaves every other cell empty; true frames are all drawn on.
const DRAWN_CELLS = 0.9;

// One byte a pixel: 1 where something is drawn. An opaque sheet's background is its corner's colour.
export function inkOf({ width, height, data }) {
  const ink = new Uint8Array(width * height);
  const words = new Uint32Array(data.buffer, data.byteOffset, width * height);
  const isClear = data[3] === 0;
  for (let i = 0; i < ink.length; i += 1) {
    ink[i] = Number(data[i * 4 + 3] > 0 && (isClear || words[i] !== words[0]));
  }

  return { width, height, ink };
}

function linesOf({ width, height, ink }) {
  const columns = new Uint32Array(width);
  const rows = new Uint32Array(height);
  for (let i = 0; i < ink.length; i += 1) {
    if (ink[i]) {
      columns[i % width] += 1;
      rows[Math.floor(i / width)] += 1;
    }
  }

  return { columns, rows };
}

export const startOf = (length, count, i) => Math.round((i * length) / count);

function drawnShare(lines, count) {
  const drawn = Array.from({ length: count }, (_, i) =>
    lines.subarray(startOf(lines.length, count, i), startOf(lines.length, count, i + 1)).some(Boolean));

  return drawn.filter(Boolean).length / (drawn.lastIndexOf(true) + 1);
}

function cutsAreClear(lines, count, average) {
  let onCuts = 0;
  for (let i = 1; i < count; i += 1) {
    const at = startOf(lines.length, count, i);
    onCuts += lines[at - 1] + lines[at];
  }

  return onCuts <= INK_ON_CUTS * average * 2 * (count - 1);
}

// The most frames that fit, as two frames in one cell have a clear cut round them too.
function countIn(lines) {
  const average = lines.reduce((sum, value) => sum + value, 0) / lines.length;
  const fits = (count) => cutsAreClear(lines, count, average) && drawnShare(lines, count) >= DRAWN_CELLS;
  const counts = Array.from({ length: Math.max(0, Math.floor(lines.length / SMALLEST_FRAME) - 1) }, (_, i) => i + 2).reverse();
  const even = counts.find((count) => lines.length % count === 0 && fits(count));

  return even ?? counts.find((count) => count <= MOST_UNEVEN && fits(count)) ?? 1;
}

export function guessGrid(map) {
  const lines = linesOf(map);
  const rows = countIn(lines.rows);
  const columns = countIn(lines.columns);
  const tall = map.height / rows;

  // Frames that touch leave no clear cut, and are most often square.
  return { columns: columns === 1 && map.width % tall === 0 ? map.width / tall : columns, rows };
}

export const cellAt = ({ width, height }, { columns, rows }, column, row) => ({
  x: startOf(width, columns, column),
  y: startOf(height, rows, row),
  width: Math.floor(width / columns),
  height: Math.floor(height / rows),
});

export function isDrawn({ width, ink }, cell) {
  for (let y = cell.y; y < cell.y + cell.height; y += 1) {
    if (ink.subarray(y * width + cell.x, y * width + cell.x + cell.width).includes(1)) {
      return true;
    }
  }

  return false;
}

// The part of a frame that any of these frames draws on, so all can be shown bigger and still line up.
export function drawnPart({ width, ink }, frames) {
  const [first] = frames;
  const part = { left: first.width, top: first.height, right: 0, bottom: 0 };
  for (const frame of frames) {
    for (let y = 0; y < frame.height; y += 1) {
      const start = (frame.y + y) * width + frame.x;
      const line = ink.subarray(start, start + frame.width);
      const left = line.indexOf(1);
      if (left >= 0) {
        part.left = Math.min(part.left, left);
        part.right = Math.max(part.right, line.lastIndexOf(1) + 1);
        part.top = Math.min(part.top, y);
        part.bottom = Math.max(part.bottom, y + 1);
      }
    }
  }

  return part.right ? { x: part.left, y: part.top, width: part.right - part.left, height: part.bottom - part.top } : { ...first, x: 0, y: 0 };
}

export const isSameSpot = (one, other) => one.x === other.x && one.y === other.y;

// Each row is one movement, up to its last drawn frame; rows with nothing on them are left out. The
// frame that is `held` stays, drawn or not.
export function stripsOf(map, grid, held = null) {
  const isKept = (cell) => isDrawn(map, cell) || (held && isSameSpot(cell, held));
  const strips = [];
  for (let row = 0; row < grid.rows; row += 1) {
    const cells = Array.from({ length: grid.columns }, (_, column) => cellAt(map, grid, column, row));
    const last = grid.keepEmpty ? cells.length - 1 : cells.findLastIndex(isKept);
    if (last >= 0) {
      strips.push({ row, frames: cells.slice(0, last + 1) });
    }
  }

  return strips.length ? strips : [{ row: 0, frames: [cellAt(map, grid, 0, 0)] }];
}
