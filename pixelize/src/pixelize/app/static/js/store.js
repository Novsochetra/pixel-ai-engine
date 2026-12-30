// The editor's one state: what is open, what is chosen, and how it is shown. Panels read it and
// call `changed()` after they change it, so every part draws again.

const listeners = new Set();

export const state = {
  page: 'editor',
  options: null,
  docs: [],
  // What the server lists for the Agents page.
  agents: [],
  activeId: null,
  tool: 'pencil',
  colour: [0, 0, 0, 255],
  // The right button's colour; clear, so it erases until another is chosen.
  second: [0, 0, 0, 0],
  mode: 'pixel',
  // What Split and Original show beside the pixel art: 'original', or 'before' an agent's work.
  against: 'original',
  grid: true,
  split: 0.5,
  settings: { palette: 'none', colours: 64, free: 0, width: 'auto', background: 'keep' },
  exportScale: 4,
  busy: '',
  hover: null,
  // From a press on the canvas until it is let go.
  isDrawing: false,
  playing: false,
  fps: 12,
  onion: false,
};

export const activeDoc = () => state.docs.find((doc) => doc.id === state.activeId) ?? null;

export function changed() {
  for (const listener of listeners) {
    listener(state);
  }
}

export function update(patch) {
  Object.assign(state, patch);
  changed();
}

export function onChange(listener) {
  listeners.add(listener);
}
