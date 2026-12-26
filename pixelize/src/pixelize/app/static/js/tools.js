import { remember } from './changes.js';
import { CLEAR } from './colour.js';
import { colourAt, floodFill, line, paint } from './pixels.js';
import { shownRect } from './player/sheet.js';
import { landing } from './tiles.js';

const LINE_TOOLS = ['pencil', 'eraser'];

export const drawsLines = (tool) => LINE_TOOLS.includes(tool);

// Each stroke is one step of undo: the pixels are kept when it starts, not at every point.
export function beginStroke(doc, tool, point, colour) {
  const at = landing(doc, point.x, point.y);
  if (!at) {
    return { changed: false };
  }

  if (tool === 'picker') {
    return { changed: false, picked: colourAt(doc.pixels, at.x, at.y) };
  }

  remember(doc);
  const changed = tool === 'fill'
    ? floodFill(doc.pixels, at.x, at.y, colour, shownRect(doc)) > 0
    : continueStroke(doc, tool, point, point, colour).changed;

  return { changed, recorded: true };
}

export function continueStroke(doc, tool, from, to, colour) {
  if (!drawsLines(tool)) {
    return { changed: false };
  }

  for (const [x, y] of line(from.x, from.y, to.x, to.y)) {
    const at = landing(doc, x, y);
    if (at) {
      paint(doc.pixels, at.x, at.y, tool === 'eraser' ? CLEAR : colour);
    }
  }

  return { changed: true };
}
