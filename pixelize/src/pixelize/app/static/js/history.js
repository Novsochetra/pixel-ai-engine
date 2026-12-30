import { copyBuffer } from './pixels.js';

// Undo keeps whole copies, size included, as pixelizing again can change the picture's size. A
// picture of 300 x 300 is 360 kB, so 60 steps stay small; a sheet of frames can be 20 MB a step.
const LIMIT = 60;
const MOST_BYTES = 300_000_000;

// A moved part is kept with the step up to here; a bigger one would push out other steps.
const MOST_PART = 4_000_000;

const bytesOf = (picture) => picture?.data.length ?? 0;

const partBytes = (selection) => bytesOf(selection?.part) + bytesOf(selection?.under);

const sizeOf = ({ data, selection }) => data.length + partBytes(selection);

const lightOf = (selection) => (partBytes(selection) > MOST_PART ? { frame: selection.frame, area: selection.area } : selection);

const tooMuch = (steps) => steps.length > LIMIT || steps.reduce((sum, step) => sum + sizeOf(step), 0) > MOST_BYTES;

// A step is the pixels, with the selection made on them and the place in their frames.
const stepOf = (pixels, { selection = null, place = null, timing = null } = {}) => ({ ...copyBuffer(pixels), selection: lightOf(selection), place, timing });

export function createHistory() {
  const past = [];
  const future = [];

  return {
    record(before, shown) {
      past.push(stepOf(before, shown));
      while (past.length > 1 && tooMuch(past)) {
        past.shift();
      }

      future.length = 0;
    },

    undo(current, shown) {
      if (!past.length) {
        return null;
      }

      future.push(stepOf(current, shown));

      return past.pop();
    },

    redo(current, shown) {
      if (!future.length) {
        return null;
      }

      past.push(stepOf(current, shown));

      return future.pop();
    },

    // A stroke that turns out to be a pinch takes back its step, leaving nothing to redo.
    cancel: () => past.pop() ?? null,

    // Changes the kept steps, when others changed the picture under them.
    revise(change) {
      [...past, ...future].forEach(change);
    },

    canUndo: () => past.length > 0,
    canRedo: () => future.length > 0,
  };
}
