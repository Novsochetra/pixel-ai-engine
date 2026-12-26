import { CLEAR } from './colour.js';
import { colourAt, floodFill, line, paint } from './pixels.js';
import { shownRect, within } from './player/sheet.js';

// Each stroke is one step of undo: the pixels are kept when it starts, not at every point.
export function beginStroke(doc, tool, point, colour) {
  const shown = shownRect(doc);
  if (!within(shown, point.x, point.y)) {
    return { changed: false };
  }

  if (tool === 'picker') {
    return { changed: false, picked: colourAt(doc.pixels, point.x, point.y) };
  }

  doc.history.record(doc.pixels);
  const changed = tool === 'fill'
    ? floodFill(doc.pixels, point.x, point.y, colour, shown) > 0
    : continueStroke(doc, tool, point, point, colour).changed;

  return { changed, recorded: true };
}

export function continueStroke(doc, tool, from, to, colour) {
  if (tool !== 'pencil' && tool !== 'eraser') {
    return { changed: false };
  }

  const shown = shownRect(doc);
  for (const [x, y] of line(from.x, from.y, to.x, to.y)) {
    if (within(shown, x, y)) {
      paint(doc.pixels, x, y, tool === 'eraser' ? CLEAR : colour);
    }
  }

  return { changed: true };
}
