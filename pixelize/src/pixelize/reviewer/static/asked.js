import { overlapOf, unionOf } from '/js/select/part.js';

// A part the user marks for Claude, beside the places a review found or without any review.

// Claude sees this much round a small part: enough to match it, and small enough to stay sharp and cheap.
const LEAST_AROUND = 24;

const listOf = ({ x, y, width, height }) => [x, y, x + width - 1, y + height - 1];

function around({ x, y, width, height }, frame) {
  const by = Math.max(LEAST_AROUND, width, height);

  return overlapOf({ x: x - by, y: y - by, width: width + by * 2, height: height + by * 2 }, frame);
}

const isInside = (area, frame) => {
  const { x, y, width, height } = overlapOf(area, frame) ?? {};

  return x === area.x && y === area.y && width === area.width && height === area.height;
};

// The same part asked for again keeps its number. Places in another frame go, as one fix never draws
// on two frames.
export function withAsked(found, { part, words, frame, size }) {
  const isKept = Boolean(found) && isInside(found.area, frame);
  const places = isKept ? found.places : [];
  const place = { area: listOf(part), wrong: words.trim(), fix: '', asked: true };
  const same = places.findIndex(({ asked, area }) => asked && area.join() === place.area.join());
  const index = same < 0 ? places.length : same;
  const seen = around(part, frame);
  const area = isKept ? unionOf(found.area, seen) : seen;

  return { index, found: { keep: '', ...(isKept ? found : {}), size, area, places: places.toSpliced(index, 1, place) } };
}

export const wordsOf = ({ asked, wrong }) => wrong || (asked ? 'Something looks off here' : '');
