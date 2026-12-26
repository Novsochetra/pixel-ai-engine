// The grid shows only where a pixel is big enough for its lines not to hide it.
const GRID_FROM_ZOOM = 6;
// It fades in on the way there, so it does not pop up in the middle of a zoom.
const GRID_FADES_FROM = 4;

export function drawGrid(context, zoom, rect) {
  if (zoom <= GRID_FADES_FROM) {
    return;
  }

  const shown = Math.min(1, (zoom - GRID_FADES_FROM) / (GRID_FROM_ZOOM - GRID_FADES_FROM));
  context.strokeStyle = `rgb(255 255 255 / ${9 * shown}%)`;
  context.lineWidth = 1;
  context.beginPath();
  for (let x = 0; x * zoom <= rect.width; x += 1) {
    context.moveTo(rect.x + x * zoom + 0.5, rect.y);
    context.lineTo(rect.x + x * zoom + 0.5, rect.y + rect.height);
  }

  for (let y = 0; y * zoom <= rect.height; y += 1) {
    context.moveTo(rect.x, rect.y + y * zoom + 0.5);
    context.lineTo(rect.x + rect.width, rect.y + y * zoom + 0.5);
  }

  context.stroke();
}
