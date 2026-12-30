import { activeDoc, changed, update } from '../store.js';
import { remember, touched } from '../changes.js';

export function setSpeed(fps) {
  const sheet = activeDoc()?.sheet;
  if (sheet?.grid.keepEmpty) {
    sheet.grid = { ...sheet.grid, fps };
    changed();
  } else {
    update({ fps });
  }
}

export function timingFor(doc, grid) {
  const timing = doc.frameTiming;
  return timing && timing.columns === grid.columns && timing.rows === grid.rows ? timing : null;
}

export function durationOf(doc, grid, column, row) {
  return timingFor(doc, grid)?.values[`${row}:${column}`] ?? null;
}

export function setDuration(doc, { grid, column, row }, ms) {
  if (ms !== null && (!Number.isInteger(ms) || ms < 10 || ms > 10000)) {
    throw new Error('Frame duration must be 10 to 10000 milliseconds, or null for the default.');
  }

  const key = `${row}:${column}`;
  const old = durationOf(doc, grid, column, row);
  if (old === ms) {
    return false;
  }

  remember(doc);
  const values = { ...timingFor(doc, grid)?.values };
  if (ms === null) {
    delete values[key];
  } else {
    values[key] = ms;
  }

  doc.frameTiming = { ...grid, values };
  touched(doc);
  return true;
}

export function duplicateTiming(doc, grid, nextGrid, column, row) {
  const timing = timingFor(doc, grid);
  if (!timing) {
    return;
  }

  const values = {};
  for (let y = 0; y < grid.rows; y += 1) {
    for (let x = 0; x < nextGrid.columns; x += 1) {
      const source = y === row && x > column ? x - 1 : x;
      const ms = timing.values[`${y}:${source}`];
      if (source < grid.columns && ms !== undefined) {
        values[`${y}:${x}`] = ms;
      }
    }
  }

  doc.frameTiming = { ...nextGrid, values };
}

export function locationOf(doc, rect) {
  const { grid } = doc.sheet;
  const column = Math.round(rect.x / (doc.pixels.width / grid.columns));
  const row = Math.round(rect.y / (doc.pixels.height / grid.rows));

  return { grid, column, row };
}

export function shownDuration(doc, rect) {
  const { grid, column, row } = locationOf(doc, rect);

  return durationOf(doc, grid, column, row);
}
