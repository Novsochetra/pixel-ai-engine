import { layerOf } from '../decode.js';
import { copyBuffer } from '../pixels.js';
import { changed } from '../store.js';

// Shows a change a few pixels at a time, so a person can follow what an agent draws.

const BEAT = 40;
// About a second for a big stroke, as a fixing Claude waits for it.
const MOST_BEATS = 24;
// Nobody waits here, so it can go slow enough to see the pixels land.
const MOST_BEATS_OF_AGENT = 60;
const PIXELS_A_BEAT = 3;

const wordsOf = ({ data, width, height }) => new Uint32Array(data.buffer, data.byteOffset, width * height);

// A hidden page runs its timers once a second, and would fall far behind.
export const isStill = () => Boolean(globalThis.document?.hidden) || Boolean(globalThis.matchMedia?.('(prefers-reduced-motion: reduce)').matches);

export const rest = () => new Promise((resolve) => setTimeout(resolve, BEAT));

function changedIn(from, to) {
  const places = [];
  for (let i = 0; i < to.length; i += 1) {
    if (from[i] !== to[i]) {
      places.push(i);
    }
  }

  return places;
}

export function* between(before, after, { isAtOnce = isStill(), most = MOST_BEATS } = {}) {
  const [from, to] = [wordsOf(before), wordsOf(after)];
  const places = changedIn(from, to);
  const beats = isAtOnce ? 1 : Math.min(most, Math.ceil(places.length / PIXELS_A_BEAT));
  const step = Math.ceil(places.length / beats);
  let last = before;
  for (let start = 0; start < places.length; start += step) {
    last = copyBuffer(last);
    const words = wordsOf(last);
    places.slice(start, start + step).forEach((i) => { words[i] = to[i]; });

    yield last;
  }
}

// The picture itself is whole already, and only what shows catches up: whoever draws next, or saves,
// never gets half a stroke.
export async function reveal(doc, before) {
  const { version, pixels } = doc;
  for (const next of between(before, pixels, { most: MOST_BEATS_OF_AGENT })) {
    if (doc.version !== version) {
      return;
    }

    doc.layer = layerOf(next);
    changed();
    await rest();
  }
}
