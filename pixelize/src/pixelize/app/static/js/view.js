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
