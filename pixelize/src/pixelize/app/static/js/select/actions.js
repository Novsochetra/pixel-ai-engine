import { remember, settle } from '../changes.js';
import { pause } from '../player/playback.js';
import { shownRect } from '../player/sheet.js';
import { activeDoc, state, update } from '../store.js';
import { showToast } from '../toast.js';
import { flipped, isSameArea, partOf } from './part.js';
import { lifted, movedArea, placed, removed, selectArea, shownSelection } from './selection.js';

// What the keys, the menu and the bar do with the selection.

// Kept in this window, with its place in the frame, so it pastes into the next frame at the same spot.
let copied = null;

export const canPaste = () => Boolean(copied && activeDoc()?.pixels);

// A part pasted or chosen is no use where it does not show.
const showSelect = () => update({ tool: 'select', mode: state.mode === 'original' ? 'pixel' : state.mode });

export function selectAll() {
  const doc = activeDoc();
  if (doc?.pixels) {
    pause();
    selectArea(doc, shownRect(doc));
    showSelect();
  }
}

export function deselect() {
  const doc = activeDoc();
  if (doc) {
    doc.selection = null;
    update({});
  }
}

function change(make) {
  const doc = activeDoc();
  const selection = shownSelection();
  if (selection) {
    pause();
    remember(doc);
    settle(doc, { ...make(doc, selection), isNudged: false });
  }
}

const isClear = ({ data }) => data.every((value, i) => i % 4 < 3 || value === 0);

// A key held down comes again and again: it must add no empty steps of undo, and copy nothing over
// what it has just cut.
function holdsArt() {
  const selection = shownSelection();

  return Boolean(selection) && !isClear(selection.part ?? partOf(activeDoc().pixels, selection.area));
}

export function removePart() {
  if (holdsArt()) {
    change(removed);
  }
}

export const flipPart = (direction) => change((doc, selection) => {
  const up = lifted(doc, selection);

  return placed(doc, { ...up, part: flipped(up.part, direction) }, up.area);
});

export function copyPart() {
  const selection = shownSelection();
  if (selection) {
    const { frame, area, part } = selection;
    copied = { part: part ?? partOf(activeDoc().pixels, area), x: area.x - frame.x, y: area.y - frame.y };
    showToast(`Copied ${area.width} × ${area.height} px`);
    update({});
  }
}

export function cutPart() {
  if (holdsArt()) {
    copyPart();
    removePart();
  }
}

const fitted = (at, length, room) => Math.min(Math.max(0, room - length), Math.max(0, at));

export function pastePart() {
  if (!canPaste()) {
    return;
  }

  pause();
  const doc = activeDoc();
  const { part } = copied;
  const { x, y, width, height } = shownRect(doc);
  const area = {
    x: x + fitted(copied.x, part.width, width),
    y: y + fitted(copied.y, part.height, height),
    width: part.width,
    height: part.height,
  };

  remember(doc);
  const above = { frame: { x, y, width, height }, area, part, under: partOf(doc.pixels, area) };
  settle(doc, placed(doc, above, area));
  showSelect();
}

// Held down, an arrow is one move, so one undo takes all of it back.
export function nudgePart(x, y, isHeld = false) {
  const doc = activeDoc();
  const selection = shownSelection();
  const area = selection && movedArea(selection, x, y);
  if (!selection || isSameArea(area, selection.area)) {
    return;
  }

  pause();
  if (!isHeld || !selection.isNudged) {
    remember(doc);
  }

  settle(doc, { ...placed(doc, lifted(doc, selection), area), isNudged: true });
}
