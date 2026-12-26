import { shownRect } from './player/sheet.js';
import { state } from './store.js';

// Where the line between the original and the pixel art sits, in Split.
export function nearSplit(doc, point, reach) {
  const lineX = doc.view.x + shownRect(doc).width * doc.view.zoom * state.split;

  return state.mode === 'split' && Math.abs(point.x - lineX) < reach;
}

// Drawing on the original would change pixels nobody can see, so the tools paint only on pixel art.
export function onPixelArt(doc, point) {
  if (state.mode === 'original') {
    return false;
  }

  return state.mode === 'pixel' || point.x > doc.view.x + shownRect(doc).width * doc.view.zoom * state.split;
}
