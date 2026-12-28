import { copyBuffer } from '../pixels.js';
import { overlapOf, wholeOf } from '../select/part.js';

// The picture as it was before an agent worked on it, so what the agent changed can be seen.

const wordsOf = ({ data, width, height }) => new Uint32Array(data.buffer, data.byteOffset, width * height);

export function changesBetween(before, after, area = wholeOf(after)) {
  const [from, to] = [wordsOf(before), wordsOf(after)];
  const { width } = after;
  const part = overlapOf(area, wholeOf(after));
  let count = 0;
  let [left, top, right, bottom] = [Infinity, Infinity, -1, -1];
  for (let y = part?.y ?? 0; y < (part ? part.y + part.height : 0); y += 1) {
    for (let x = part.x; x < part.x + part.width; x += 1) {
      if (from[y * width + x] !== to[y * width + x]) {
        count += 1;
        [left, top, right, bottom] = [Math.min(left, x), Math.min(top, y), Math.max(right, x), y];
      }
    }
  }

  return { count, area: count ? { x: left, y: top, width: right - left + 1, height: bottom - top + 1 } : null };
}

// Puts only what changed between two copies of a part into a picture, so what others drew stays.
export function patch(buffer, { before, after, at }) {
  const [from, to, into] = [wordsOf(before), wordsOf(after), wordsOf(buffer)];
  for (let i = 0; i < to.length; i += 1) {
    if (from[i] !== to[i]) {
      into[(at.y + Math.floor(i / after.width)) * buffer.width + at.x + (i % after.width)] = to[i];
    }
  }
}

export function startBefore(doc, pixels = doc.pixels) {
  doc.before = { pixels: copyBuffer(pixels), layer: null, isOver: false, seen: null };
}

// An agent that draws many times is compared with the picture it began with. After a save its work
// was over, so its next change begins a new comparison.
export function keepBefore(doc, pixels) {
  if (!beforeOf(doc) || doc.before.isOver) {
    startBefore(doc, pixels);
  }
}

export function dropBefore(doc) {
  doc.before = null;
}

// A picture of another size has no pixel in the same place, so there is nothing to compare.
export function beforeOf({ before, pixels }) {
  const fits = before && pixels && before.pixels.width === pixels.width && before.pixels.height === pixels.height;

  return fits ? before : null;
}

// Counted once for each version: a sheet has millions of pixels, and the page draws at every move.
export function changesOf(doc) {
  const before = beforeOf(doc);
  if (!before) {
    return { count: 0, area: null };
  }

  if (before.seen?.version !== doc.version) {
    before.seen = { version: doc.version, ...changesBetween(before.pixels, doc.pixels) };
  }

  return before.seen;
}
