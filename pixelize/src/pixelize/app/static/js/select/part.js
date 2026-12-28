import { makeBuffer } from '../pixels.js';

// A part is a small picture of its own, cut from a bigger one. An area is { x, y, width, height }.

const wordsOf = ({ data, width, height }) => new Uint32Array(data.buffer, data.byteOffset, width * height);

export const wholeOf = ({ width, height }) => ({ x: 0, y: 0, width, height });

// Claude names an area by its corners, both ends included.
export const rectOf = ([left, top, right, bottom]) => ({ x: left, y: top, width: right - left + 1, height: bottom - top + 1 });

export const isSameArea = (one, other) =>
  one.x === other.x && one.y === other.y && one.width === other.width && one.height === other.height;

export function unionOf(one, other) {
  const x = Math.min(one.x, other.x);
  const y = Math.min(one.y, other.y);

  return {
    x,
    y,
    width: Math.max(one.x + one.width, other.x + other.width) - x,
    height: Math.max(one.y + one.height, other.y + other.height) - y,
  };
}

export function overlapOf(one, other) {
  const x = Math.max(one.x, other.x);
  const y = Math.max(one.y, other.y);
  const width = Math.min(one.x + one.width, other.x + other.width) - x;
  const height = Math.min(one.y + one.height, other.y + other.height) - y;

  return width > 0 && height > 0 ? { x, y, width, height } : null;
}

const putAll = (row, to, start) => to.set(row, start);

const ALPHA = new Uint32Array(new Uint8Array([0, 0, 0, 255]).buffer)[0];

function putDrawn(row, to, start) {
  for (let i = 0; i < row.length; i += 1) {
    if (row[i] & ALPHA) {
      to[start + i] = row[i];
    }
  }
}

// Nothing is put outside the bounds, so a part that hangs over the edge of a frame never lands on
// the next one. With `isSeeThrough` its clear pixels leave what is under them.
export function putPart(buffer, part, { at, bounds, isSeeThrough }) {
  const kept = overlapOf({ ...at, width: part.width, height: part.height }, overlapOf(bounds, wholeOf(buffer)));
  if (!kept) {
    return;
  }

  const [from, to] = [wordsOf(part), wordsOf(buffer)];
  const putRow = isSeeThrough ? putDrawn : putAll;
  for (let y = kept.y; y < kept.y + kept.height; y += 1) {
    const start = (y - at.y) * part.width + kept.x - at.x;
    putRow(from.subarray(start, start + kept.width), to, y * buffer.width + kept.x);
  }
}

// What an area holds; outside the picture it is clear.
export function partOf(buffer, { x, y, width, height }) {
  const part = makeBuffer(width, height);
  putPart(part, buffer, { at: { x: -x, y: -y }, bounds: wholeOf(part), isSeeThrough: false });

  return part;
}

export function flipped(part, direction) {
  const { width, height } = part;
  const result = makeBuffer(width, height);
  const [from, to] = [wordsOf(part), wordsOf(result)];
  for (let y = 0; y < height; y += 1) {
    for (let x = 0; x < width; x += 1) {
      const source = direction === 'horizontal' ? y * width + width - 1 - x : (height - 1 - y) * width + x;
      to[y * width + x] = from[source];
    }
  }

  return result;
}
