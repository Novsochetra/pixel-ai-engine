// A view is where the stage looks: the world place in its top left corner, and the zoom.
export const LEVELS = [1, 2, 3, 4, 6, 8];
export const CLOSE = 3;
const FIT_EDGE = 16;

export function fitZoom(box, stage) {
  const room = Math.min(
    (stage.width - FIT_EDGE) / box.width,
    (stage.height - FIT_EDGE) / box.height,
  );

  return room >= 1 ? Math.floor(room) : Math.max(room, 0.02);
}

export function centredOn(box, zoom, stage) {
  return {
    zoom,
    left: box.x + box.width / 2 - stage.width / zoom / 2,
    top: box.y + box.height / 2 - stage.height / zoom / 2,
  };
}

export const fitted = (box, stage) => centredOn(box, fitZoom(box, stage), stage);

// A mark larger than the stage at 3x is shown whole instead.
export const closeTo = (mark, stage) => centredOn(mark, Math.min(CLOSE, fitZoom(mark, stage)), stage);

export function nextLevel(zoom, larger) {
  return larger
    ? (LEVELS.find((level) => level > zoom) ?? LEVELS.at(-1))
    : (LEVELS.findLast((level) => level < zoom) ?? zoom);
}

export function zoomedAt(view, point, zoom) {
  return {
    zoom,
    left: view.left + point.x / view.zoom - point.x / zoom,
    top: view.top + point.y / view.zoom - point.y / zoom,
  };
}

export const moved = (view, across, down) => ({
  ...view,
  left: view.left - across / view.zoom,
  top: view.top - down / view.zoom,
});

export const toWorld = (view, point) => ({
  x: view.left + point.x / view.zoom,
  y: view.top + point.y / view.zoom,
});

export const toStage = (view, box) => ({
  x: (box.x - view.left) * view.zoom,
  y: (box.y - view.top) * view.zoom,
  width: box.width * view.zoom,
  height: box.height * view.zoom,
});

export const zoomLabel = (zoom) => (zoom >= 1 ? `${zoom}×` : `${Math.round(zoom * 100)}%`);
