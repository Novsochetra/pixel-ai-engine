import { copyBuffer } from './pixels.js';

// Undo keeps whole copies, size included, as pixelizing again can change the picture's size. A
// picture of 300 x 300 is 360 kB, so 60 steps stay small; a sheet of frames can be 20 MB a step.
const LIMIT = 60;
const MOST_BYTES = 300_000_000;

const tooMuch = (steps) => steps.length > LIMIT || steps.reduce((sum, { data }) => sum + data.length, 0) > MOST_BYTES;

export function createHistory() {
  const past = [];
  const future = [];

  return {
    record(before) {
      past.push(copyBuffer(before));
      while (past.length > 1 && tooMuch(past)) {
        past.shift();
      }

      future.length = 0;
    },

    undo(current) {
      if (!past.length) {
        return null;
      }

      future.push(copyBuffer(current));

      return past.pop();
    },

    redo(current) {
      if (!future.length) {
        return null;
      }

      past.push(copyBuffer(current));

      return future.pop();
    },

    // A stroke that turns out to be a pinch takes back its step, leaving nothing to redo.
    cancel: () => past.pop() ?? null,

    canUndo: () => past.length > 0,
    canRedo: () => future.length > 0,
  };
}
