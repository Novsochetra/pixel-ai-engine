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

export const zoomText = (zoom) => (zoom >= 1 ? `${zoom}×` : `1/${Math.round(1 / zoom)}×`);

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
    x: Math.round(pointX - (pointX - view.x) * ratio),
    y: Math.round(pointY - (pointY - view.y) * ratio),
  };
}

export const toPixel = (view, screenX, screenY) => ({
  x: Math.floor((screenX - view.x) / view.zoom),
  y: Math.floor((screenY - view.y) / view.zoom),
});

const SHRINKS = [1 / 16, 1 / 8, 1 / 4, 1 / 2];

// A pinch lands on the nearest whole zoom (or whole shrink), so the art stays sharp while it moves.
export function snapZoom(zoom) {
  const distance = (step) => Math.abs(Math.log(step / zoom));

  return [...SHRINKS, ...ZOOMS].reduce((best, step) => (distance(step) < distance(best) ? step : best));
}

const middle = ([a, b]) => ({ x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 });
const spread = ([a, b]) => Math.hypot(a.x - b.x, a.y - b.y) || 1;

// Two fingers zoom by how far apart they move, and the spot between them stays under them.
export function pinchView(start, from, to) {
  const zoom = snapZoom(start.zoom * (spread(to) / spread(from)));
  const ratio = zoom / start.zoom;
  const before = middle(from);
  const after = middle(to);

  return {
    zoom,
    x: Math.round(after.x - (before.x - start.x) * ratio),
    y: Math.round(after.y - (before.y - start.y) * ratio),
  };
}

// Zoom eases on a log scale, so 2× to 3× takes as long as 32× to 48×. The screen position moves in
// step with the zoom, so the point the zoom is about stays still all the way.
export function viewBetween(from, to, progress) {
  if (progress >= 1) {
    return to;
  }

  const eased = 1 - (1 - Math.max(0, progress)) ** 3;
  const zoom = from.zoom * (to.zoom / from.zoom) ** eased;
  const along = from.zoom === to.zoom ? eased : (zoom - from.zoom) / (to.zoom - from.zoom);

  return { zoom, x: from.x + (to.x - from.x) * along, y: from.y + (to.y - from.y) * along };
}

// A mouse notch is about 100 and zooms one step; a trackpad sends many small deltas, a pinch
// (ctrlKey) smaller still, so they add up to a step.
const WHEEL_STEP = 50;

export function wheelStep(carry, { deltaY, deltaMode, ctrlKey }) {
  const scale = deltaMode === 1 ? 40 : ctrlKey ? 6 : 1;
  const total = carry + deltaY * scale;
  if (Math.abs(total) < WHEEL_STEP) {
    return { zoom: null, carry: total };
  }

  return { zoom: total < 0 ? 'in' : 'out', carry: 0 };
}
