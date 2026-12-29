// What the Tiles page shows now. Its parts read it, and `tilesChanged` draws them again.

const listeners = new Set();

export const model = {
  sets: [],
  isLoaded: false,
  chosen: null,
  // The step picked by hand, or null to go along with the newest one.
  step: null,
  tool: 'move',
  // The decor piece in hand, counted from 1, and where the pointer is, in room pixels.
  piece: 0,
  hover: null,
  view: null,
  // What lies open beside the room: 'check' for marks and notes, 'about' for the settings, or nothing.
  drawer: '',
  // The mark or note that was pressed last, such as "mark 3".
  spot: '',
  // A spot to bring to the middle as soon as its picture shows.
  target: null,
  // A circle that waits for its words, and blocks that wait for the server: both in room pixels or blocks.
  draft: null,
  painted: [],
};

export const chosenSet = () => model.sets.find(({ number }) => number === model.chosen) ?? model.sets.at(-1) ?? null;

export function tilesChanged(patch = {}) {
  Object.assign(model, patch);
  listeners.forEach((listener) => listener());
}

export const onTilesChange = (listener) => listeners.add(listener);
