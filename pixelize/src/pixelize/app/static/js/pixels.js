import { keyOf, nearest, sameColour } from './colour.js';

// A picture is { width, height, data }, the data four bytes a pixel as in a canvas's ImageData.

export const makeBuffer = (width, height) => ({ width, height, data: new Uint8ClampedArray(width * height * 4) });

export const copyBuffer = ({ width, height, data }) => ({ width, height, data: new Uint8ClampedArray(data) });

export const inside = ({ width, height }, x, y) => x >= 0 && y >= 0 && x < width && y < height;

export function colourAt({ width, data }, x, y) {
  const at = (y * width + x) * 4;

  return [data[at], data[at + 1], data[at + 2], data[at + 3]];
}

export function paint({ width, data }, x, y, colour) {
  data.set(colour, (y * width + x) * 4);
}

const wholeOf = ({ width, height }) => ({ x: 0, y: 0, width, height });

// Four ways only, as pixel art fills: a diagonal gap in an outline keeps the fill inside.
export function floodFill(buffer, x, y, colour, area = wholeOf(buffer)) {
  const target = colourAt(buffer, x, y);
  if (sameColour(target, colour)) {
    return 0;
  }

  const isInArea = (px, py) => px >= area.x && py >= area.y && px < area.x + area.width && py < area.y + area.height;
  const queue = [[x, y]];
  let changed = 0;
  while (queue.length) {
    const [px, py] = queue.pop();
    if (!isInArea(px, py) || !sameColour(colourAt(buffer, px, py), target)) {
      continue;
    }

    paint(buffer, px, py, colour);
    changed += 1;
    queue.push([px + 1, py], [px - 1, py], [px, py + 1], [px, py - 1]);
  }

  return changed;
}

// The colours a picture uses, most used first; clear pixels are not a colour. Each pixel is read as
// one number: a sheet of frames has millions, and this runs after each stroke.
export function paletteOf({ width, height, data }) {
  const words = new Uint32Array(data.buffer, data.byteOffset, width * height);
  const counts = new Map();
  for (let i = 0; i < words.length; i += 1) {
    if (data[i * 4 + 3]) {
      const known = counts.get(words[i]);
      if (known) {
        known.count += 1;
      } else {
        counts.set(words[i], { colour: [...data.subarray(i * 4, i * 4 + 4)], count: 1 });
      }
    }
  }

  return [...counts.values()].sort((one, other) => other.count - one.count);
}

// Moves what is drawn in an area; what goes over its edge is lost, and never lands on a next frame.
export function moveArea(buffer, area, byX, byY) {
  const before = copyBuffer(buffer);
  const kept = (value, start, length) => value >= start && value < start + length;
  for (let y = area.y; y < area.y + area.height; y += 1) {
    for (let x = area.x; x < area.x + area.width; x += 1) {
      const [fromX, fromY] = [x - byX, y - byY];
      const isKept = kept(fromX, area.x, area.width) && kept(fromY, area.y, area.height);
      paint(buffer, x, y, isKept ? colourAt(before, fromX, fromY) : [0, 0, 0, 0]);
    }
  }
}

export function replaceColour({ data }, from, to) {
  let changed = 0;
  for (let at = 0; at < data.length; at += 4) {
    if (keyOf([data[at], data[at + 1], data[at + 2], data[at + 3]]) === keyOf(from)) {
      data.set(to, at);
      changed += 1;
    }
  }

  return changed;
}

// Every colour moves to the one nearest it in the palette, so a set of pictures shares colours.
export function snapToPalette({ data }, palette) {
  const chosen = new Map();
  for (let at = 0; at < data.length; at += 4) {
    if (!data[at + 3]) {
      continue;
    }

    const colour = [data[at], data[at + 1], data[at + 2], 255];
    const key = keyOf(colour);
    if (!chosen.has(key)) {
      chosen.set(key, nearest(colour, palette));
    }

    data.set(chosen.get(key).slice(0, 3), at);
  }
}

export function scaleUp(buffer, scale) {
  const bigger = makeBuffer(buffer.width * scale, buffer.height * scale);
  for (let y = 0; y < bigger.height; y += 1) {
    for (let x = 0; x < bigger.width; x += 1) {
      paint(bigger, x, y, colourAt(buffer, Math.floor(x / scale), Math.floor(y / scale)));
    }
  }

  return bigger;
}

// The pixels of a straight line, so a quick stroke leaves no gaps between pointer events.
export function line(fromX, fromY, toX, toY) {
  const points = [];
  const steps = Math.max(Math.abs(toX - fromX), Math.abs(toY - fromY));
  for (let step = 0; step <= steps; step += 1) {
    const share = steps ? step / steps : 0;
    points.push([Math.round(fromX + (toX - fromX) * share), Math.round(fromY + (toY - fromY) * share)]);
  }

  return points;
}
