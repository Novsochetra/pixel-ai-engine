import { pause } from '../player/playback.js';
import { chooseFrameAt, shownRect, within } from '../player/sheet.js';

const MOST_ZOOM = 16;
// The place takes at most this share of the canvas, so what is around it still shows.
const SHARE = 0.5;

// Where the line of Split goes to be in the middle of the canvas, and never past the picture's edge.
export const splitInMiddle = ({ zoom, x }, { shown, box }) => Math.min(1, Math.max(0, (box.width / 2 - x) / (shown.width * zoom)));

// The view with a place in the middle, close enough to see its pixels.
export function viewAround(area, { shown, box, least }) {
  const close = Math.floor(Math.min((box.width * SHARE) / area.width, (box.height * SHARE) / area.height));
  const zoom = Math.max(least, Math.min(MOST_ZOOM, close));
  const middle = { x: area.x - shown.x + area.width / 2, y: area.y - shown.y + area.height / 2 };

  return { zoom, x: Math.round(box.width / 2 - middle.x * zoom), y: Math.round(box.height / 2 - middle.y * zoom) };
}

// Out of the repeated tiles too, as a mark shows on the one picture only.
export function showFrameWith(doc, { x, y }) {
  doc.tiled = false;
  if (doc.sheet && !within(shownRect(doc), x, y)) {
    pause();
    chooseFrameAt(doc, x, y);
  }
}
