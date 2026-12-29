import { frameOf } from './facts.js';

// The small name signs on the stage: of the game's screen, of each zone and of each open note. They keep their size at
// every zoom, and a hand can take hold of them.

const HIGH = 18;
const PADDING = 6;

const pulledTo = (pulled, id, spot) => (pulled?.id === id ? { ...spot, x: pulled.x, y: pulled.y ?? spot.y } : spot);

export const isNoteShown = ({ id, is_done: isDone, scroll }, chosen) => (scroll ?? null) === null && (!isDone || id === chosen);

export function signsOf(scene, { pulled, note }) {
  const frame = pulledTo(pulled, 'frame', { x: scene.frame_x, y: scene.frame_y });
  const screen = scene.is_frame_shown ? [{ kind: 'frame', id: 'frame', text: `Game screen ${scene.frame_width}×${scene.frame_height}`, ...frame }] : [];
  const marks = scene.marks.map(({ id, name, x }) => ({ kind: 'mark', id, text: name, ...pulledTo(pulled, id, { x, y: 0 }) }));
  const notes = scene.notes.filter((each) => isNoteShown(each, note))
    .map(({ id, box }) => ({ kind: 'note', id, text: '!', x: box[0], y: box[1] }));

  return [...screen, ...marks, ...notes];
}

// Zones hang from the top of the stage, so their names show however far down one looks.
export function placed(sign, view, widthOf) {
  const width = Math.max(HIGH, widthOf(sign.text) + PADDING * 2);
  const left = Math.round(view.x + sign.x * view.zoom);
  const top = Math.round(view.y + sign.y * view.zoom) - HIGH;

  return { ...sign, left, top: sign.kind === 'mark' ? 0 : top, width, height: HIGH };
}

export const signAt = (signs, { x, y }) =>
  signs.findLast(({ left, top, width, height }) => x >= left && x < left + width && y >= top && y < top + height) ?? null;

export const frameShown = (scene, pulled) => {
  const { x, y } = pulledTo(pulled, 'frame', { x: scene.frame_x, y: scene.frame_y });
  const { left, top, right, bottom } = frameOf(scene);

  return { left: x, top: y, right: x + right - left, bottom: y + bottom - top };
};
