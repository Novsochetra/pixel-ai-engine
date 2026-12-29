// A step shows one or more pictures one under the other. A spot is kept in the pixels of its own picture,
// so an agent finds it there.

const isIn = ({ image, x, y }, across, down) => across >= x && down >= y && across < x + image.width && down < y + image.height;

const clip = (value, most) => Math.max(0, Math.min(Math.round(value), most));

// The picture under the middle of a circle, and the circle in its pixels; null where no picture is.
export function spotIn(placed, [left, top, right, bottom]) {
  const found = placed.find((item) => isIn(item, (left + right) / 2, (top + bottom) / 2));
  if (!found) {
    return null;
  }

  const { image, x, y, name } = found;

  return { picture: name, box: [clip(left - x, image.width), clip(top - y, image.height), clip(right - x, image.width), clip(bottom - y, image.height)] };
}

// Where a spot of a picture is on the stage; null when that picture does not show.
export function onStage(placed, { picture, box }) {
  const found = box && placed.find(({ name }) => name === picture);
  if (!found) {
    return null;
  }

  const { x, y } = found;

  return [box[0] + x, box[1] + y, box[2] + x, box[3] + y];
}

// The picture that is nearest to a place on the stage, with that place in its own pixels, kept inside it.
export function nearestTo(placed, spot) {
  const inside = placed.map(({ image, x, y, name }) => ({ name, x: clip(spot.x - x, image.width), y: clip(spot.y - y, image.height), left: x, top: y }));
  const far = ({ x, y, left, top }) => Math.hypot(left + x - spot.x, top + y - spot.y);

  return inside.reduce((best, each) => (far(each) < far(best) ? each : best));
}
