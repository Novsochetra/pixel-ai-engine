import { layerOf } from '../decode.js';
import { originalUnder } from '../original.js';
import { shownRect } from '../player/sheet.js';
import { activeDoc, state, update } from '../store.js';
import { beforeOf } from './before.js';

// The canvas shows the art over another picture: the original file, or the art before the agent's work.

export const isBefore = () => state.against === 'before';

export const showOriginal = (mode) => update({ mode, against: 'original' });

export const showBefore = (mode) => update({ mode, against: 'before' });

export function toggleBefore() {
  if (activeDoc() && beforeOf(activeDoc())) {
    showBefore(isBefore() && state.mode === 'original' ? 'pixel' : 'original');
  }
}

export function otherUnder(doc, rect) {
  const shown = shownRect(doc);
  if (!isBefore()) {
    // The original is smoothed down to the same frame, so both line up pixel for pixel.
    return { source: doc.original, isSmooth: true, ...originalUnder(doc, shown, rect) };
  }

  const before = beforeOf(doc);
  if (!before) {
    return null;
  }

  before.layer ??= layerOf(before.pixels);

  return { source: before.layer, isSmooth: false, part: shown, rect };
}
