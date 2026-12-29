import { centred, fitZoom, middle } from '../view.js';

// The least zoom one can judge a step by. A cut piece still has two spots for each pixel.
const LEAST = { pieces: 1, pixels: 2, tiles: 2, room: 2 };
const NEAR = 4;
const EDGE = 16;

// Where a step's picture begins: whole when that is large enough to judge it, or else from its top left end.
export function startView({ kind, width, height }, box) {
  const fits = kind === 'room' ? Math.floor((box.height * 0.9) / height) : fitZoom(width, height, box.width, box.height);
  const view = centred(width, height, box.width, box.height, Math.max(LEAST[kind] ?? 0, fits));

  return { ...view, x: Math.max(view.x, EDGE), y: Math.max(view.y, EDGE) };
}

// A spot in the middle, near enough to judge it.
export function viewOf([left, top, right, bottom], zoom, box) {
  const near = Math.max(NEAR, Math.round(zoom));
  const at = middle([{ x: left, y: top }, { x: right, y: bottom }]);

  return { zoom: near, x: Math.round(box.width / 2 - at.x * near), y: Math.round(box.height / 2 - at.y * near) };
}

// The part of the stage that the open side leaves free: beside it, or over it on a phone.
export function freeBox({ width, height }, { offsetWidth, offsetHeight }) {
  return offsetWidth < width ? { width: width - offsetWidth, height } : { width, height: height - offsetHeight };
}
