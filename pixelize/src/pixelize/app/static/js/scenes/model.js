// What the Scenes page shows now. Its parts read it, and `scenesChanged` draws them again.

const listeners = new Set();

export const model = {
  // Every scene in short, and the chosen one whole: its layers lie from the back to the front.
  list: [],
  isLoaded: false,
  chosen: null,
  scene: null,
  // Numbers of layers and groups.
  selected: new Set(),
  tool: 'point',
  view: null,
  // How far the selection is moved before the server hears of it, or copied when `isCopy`.
  drag: null,
  // A box pulled over the layers, or round a spot for a note, in scene pixels.
  marquee: null,
  // A note that waits for its words: its box.
  draft: null,
  note: null,
  side: 'layers',
  isSideShown: true,
  onlySeen: false,
  folded: new Set(),
  // A person's hand on the zone or the game's screen: { id, x, y } until the server has it.
  pulled: null,
  // The scene as the game shows it: where the screen's left edge is, and whether it walks by itself.
  scroll: null,
};

export function scenesChanged(patch = {}) {
  Object.assign(model, patch);
  listeners.forEach((listener) => listener());
}

export const onScenesChange = (listener) => listeners.add(listener);

export const select = (ids) => scenesChanged({ selected: new Set(ids) });
