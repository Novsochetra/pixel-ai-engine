const TAP = 6;
const TAP_SIZE = 24;

export function boxBetween(start, end, zoom) {
  const small = Math.hypot(end.x - start.x, end.y - start.y) * zoom < TAP;
  if (small) {
    return { x: Math.round(start.x - TAP_SIZE / 2), y: Math.round(start.y - TAP_SIZE / 2), width: TAP_SIZE, height: TAP_SIZE };
  }

  const x = Math.floor(Math.min(start.x, end.x));
  const y = Math.floor(Math.min(start.y, end.y));

  return {
    x,
    y,
    width: Math.max(1, Math.ceil(Math.max(start.x, end.x)) - x),
    height: Math.max(1, Math.ceil(Math.max(start.y, end.y)) - y),
  };
}

// The note stands under the circle, or over it near the bottom edge, and never leaves the stage.
export function notePlace(circle, note, stage) {
  const edge = 8;
  const under = circle.y + circle.height + edge;
  const y = under + note.height + edge <= stage.height ? under : circle.y - note.height - edge;
  const keep = (at, size, room) => Math.max(edge, Math.min(at, room - size - edge));

  return { x: keep(circle.x, note.width, stage.width), y: keep(y, note.height, stage.height) };
}
