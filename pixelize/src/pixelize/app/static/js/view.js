// Pixel art stays sharp only at whole-number zooms: one pixel becomes n x n screen pixels.
export const ZOOMS = [1, 2, 3, 4, 6, 8, 12, 16, 24, 32, 48, 64];

export function fitZoom(width, height, boxWidth, boxHeight) {
  const room = Math.min(boxWidth / width, boxHeight / height) * 0.9;
  if (room >= 1) {
    return ZOOMS.findLast((zoom) => zoom <= room) ?? 1;
  }

  // Too big for the box at 1x: shrink by a whole factor instead.
  return 1 / Math.ceil(1 / room);
}

export const zoomIn = (zoom) => (zoom < 1 ? Math.min(1, zoom * 2) : (ZOOMS.find((step) => step > zoom) ?? zoom));

export const zoomOut = (zoom) => (zoom <= 1 ? Math.max(1 / 16, zoom / 2) : (ZOOMS.findLast((step) => step < zoom) ?? zoom));

export const zoomText = (zoom) => (zoom >= 1 ? `${Number(zoom.toFixed(1))}×` : `1/${Math.round(1 / zoom)}×`);

// The picture centred in the box: x and y are where its top-left corner sits on the screen.
export function centred(width, height, boxWidth, boxHeight, zoom) {
  return {
    zoom,
    x: Math.round((boxWidth - width * zoom) / 2),
    y: Math.round((boxHeight - height * zoom) / 2),
  };
}

// The new zoom keeps the pixel under the pointer where it was.
export function zoomAround(view, zoom, pointX, pointY) {
  const ratio = zoom / view.zoom;

  return {
    zoom,
    x: pointX - (pointX - view.x) * ratio,
    y: pointY - (pointY - view.y) * ratio,
  };
}

// Only where a view rests: rounding every step of a zoom would let the point drift away.
export const onWholePixels = ({ zoom, x, y }) => ({ zoom, x: Math.round(x), y: Math.round(y) });

export const toPixel = (view, screenX, screenY) => ({
  x: Math.floor((screenX - view.x) / view.zoom),
  y: Math.floor((screenY - view.y) / view.zoom),
});

const STEPS = [1 / 16, 1 / 8, 1 / 4, 1 / 2, ...ZOOMS];

function nearestStep(steps, zoom) {
  const distance = (step) => Math.abs(Math.log(step / zoom));

  return steps.reduce((best, step) => (distance(step) < distance(best) ? step : best));
}

const inRange = (zoom) => Math.min(STEPS.at(-1), Math.max(STEPS[0], zoom));

export const middle = ([a, b]) => ({ x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 });
const spread = ([a, b]) => Math.hypot(a.x - b.x, a.y - b.y) || 1;

// Two fingers zoom by how far apart they move, and the spot between them stays under them.
export function pinchView(start, from, to) {
  const zoom = inRange(start.zoom * (spread(to) / spread(from)));
  const ratio = zoom / start.zoom;
  const before = middle(from);
  const after = middle(to);

  return {
    zoom,
    x: after.x - (before.x - start.x) * ratio,
    y: after.y - (before.y - start.y) * ratio,
  };
}

// Zoom moves on a log scale, so 2× to 3× takes as long as 32× to 48×. The screen position moves in
// step with the zoom, so the point the zoom is about stays still all the way.
export function viewBetween(from, to, share) {
  const zoomLeft = Math.abs(Math.log2(to.zoom / from.zoom)) * (1 - share);
  const wayLeft = Math.hypot(to.x - from.x, to.y - from.y) * (1 - share);
  if (zoomLeft < 0.001 && wayLeft < 0.5) {
    return to;
  }

  const zoom = from.zoom * (to.zoom / from.zoom) ** share;
  const along = from.zoom === to.zoom ? share : (zoom - from.zoom) / (to.zoom - from.zoom);

  return { zoom, x: from.x + (to.x - from.x) * along, y: from.y + (to.y - from.y) * along };
}

// The view closes the same share of what is left in the same time, so a goal that moves with the
// hand never makes it start again, and it feels alike at 60 and at 120 frames a second.
const FOLLOW_MS = 45;

export const followShare = (elapsed) => 1 - Math.exp(-Math.max(0, elapsed) / FOLLOW_MS);

// Browsers send a trackpad pinch as a wheel with ctrlKey, 100 for each e-fold the fingers spread.
const PINCH_PER_DOUBLE = 100 * Math.LN2;
const WHEEL_PER_DOUBLE = 200;
// A mouse notch is 100 or more in one event; a hard swipe sends as much, and must not race.
const MOST_AT_ONCE = 0.5;

function wheelDoubles({ deltaY, deltaMode, ctrlKey }) {
  const pixels = deltaMode === 1 ? deltaY * 40 : deltaY;
  const doubles = -pixels / (ctrlKey ? PINCH_PER_DOUBLE : WHEEL_PER_DOUBLE);

  return Math.min(MOST_AT_ONCE, Math.max(-MOST_AT_ONCE, doubles));
}

export const isNotch = (event) => Math.abs(wheelDoubles(event)) === MOST_AT_ONCE;

export const wheelZoom = (zoom, event) => inRange(zoom * 2 ** wheelDoubles(event));

// Settles onward, never back to where the wheel began: a slow notch or a small swipe still counts.
export function settleZoom(from, zoom, least = 0.015) {
  if (Math.abs(Math.log2(zoom / from)) < least) {
    return from;
  }

  const onward = STEPS.filter((step) => (zoom > from ? step > from : step < from));

  return onward.length ? nearestStep(onward, zoom) : from;
}
