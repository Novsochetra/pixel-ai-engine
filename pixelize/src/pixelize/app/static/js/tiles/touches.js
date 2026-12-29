import { hexOf } from '../colour.js';
import { copyBuffer } from '../pixels.js';

// A tile picture in the editor and the same picture on the server, where the user and agents change it at once.

const HALF = 128;

const wordsOf = ({ data }) => new Uint32Array(data.buffer, data.byteOffset, data.length / 4);

export const isSameSize = (one, other) => one.width === other.width && one.height === other.height;

const placesWhere = (one, other) => {
  const [these, those] = [wordsOf(one), wordsOf(other)];
  const found = [];
  these.forEach((word, at) => word !== those[at] && found.push(at));

  return found;
};

// What was drawn since the picture last came from the server, as it takes it: [x, y, colour].
export function drawnSince(base, now) {
  return placesWhere(base, now).map((at) => {
    const [red, green, blue, alpha] = now.data.subarray(at * 4, at * 4 + 4);

    return [at % now.width, Math.floor(at / now.width), alpha < HALF ? 'clear' : hexOf([red, green, blue])];
  });
}

// The server's newer picture with what was drawn here meanwhile still on it.
export function merged({ base, now, next }) {
  const pixels = copyBuffer(next);
  const [old, mine, out] = [base, now, pixels].map(wordsOf);
  out.forEach((_, at) => mine[at] !== old[at] && (out[at] = mine[at]));

  return pixels;
}

// A step of undo takes in what others changed since, so it takes back only what was drawn here.
export function reviseWith(base, next) {
  const places = placesWhere(base, next);
  const [old, fresh] = [wordsOf(base), wordsOf(next)];

  return (step) => {
    if (isSameSize(step, next)) {
      const words = wordsOf(step);
      places.forEach((at) => words[at] === old[at] && (words[at] = fresh[at]));
    }
  };
}
