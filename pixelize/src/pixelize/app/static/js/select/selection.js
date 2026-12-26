import { makeBuffer } from '../pixels.js';
import { shownRect } from '../player/sheet.js';
import { activeDoc, state } from '../store.js';
import { isSameArea, overlapOf, partOf, putPart } from './part.js';

// A picture's `selection` is the area chosen in the frame it was chosen in. Once moved, it also has
// its `part` and what lies `under` it, so it can move on without rubbing out what it passes over.
// It is replaced, never changed, as undo keeps it with the pixels.

// The part is good only for the pixels it was put on: any other change to the picture settles it.
export function selectionOf(doc) {
  const { selection } = doc;
  if (!selection || !isSameArea(selection.frame, shownRect(doc))) {
    return null;
  }

  const { frame, area, part, version } = selection;

  return part && version === doc.version ? selection : { frame, area: overlapOf(area, frame) };
}

// Only the Select tool shows and works on it, so a forgotten selection never surprises another tool.
export function shownSelection() {
  const doc = activeDoc();

  return state.tool === 'select' && state.mode !== 'original' && doc?.pixels ? selectionOf(doc) : null;
}

export function selectArea(doc, area) {
  const { x, y, width, height } = shownRect(doc);
  const frame = { x, y, width, height };
  const kept = overlapOf(area, frame);
  doc.selection = kept && { frame, area: kept };
}

export function lifted(doc, selection) {
  const { area, part } = selection;

  return part ? selection : { ...selection, part: partOf(doc.pixels, area), under: makeBuffer(area.width, area.height) };
}

// A copy leaves behind what is there now, the first one with it.
export function duplicated(doc, selection) {
  const now = partOf(doc.pixels, selection.area);

  return { ...selection, part: selection.part ?? now, under: now };
}

// Puts the part in another place, or changed in the same one, and gives back what was under it.
export function placed(doc, selection, area) {
  const { frame, part, under } = selection;
  putPart(doc.pixels, under, { at: selection.area, bounds: frame, isSeeThrough: false });
  const nowUnder = partOf(doc.pixels, area);
  putPart(doc.pixels, part, { at: area, bounds: frame, isSeeThrough: true });

  return { ...selection, area, under: nowUnder };
}

export function removed(doc, selection) {
  const { frame, area, under } = lifted(doc, selection);
  putPart(doc.pixels, under, { at: area, bounds: frame, isSeeThrough: false });

  return { frame, area: overlapOf(area, frame) };
}

const between = (value, least, most) => Math.min(most, Math.max(least, value));

// At least one row and column stay in the frame, so a part can always be pulled back.
export function movedArea({ frame, area }, byX, byY) {
  return {
    ...area,
    x: between(area.x + byX, frame.x - area.width + 1, frame.x + frame.width - 1),
    y: between(area.y + byY, frame.y - area.height + 1, frame.y + frame.height - 1),
  };
}
