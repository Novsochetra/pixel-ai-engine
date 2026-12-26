import { fittedView } from './stage.js';
import { activeDoc, update } from './store.js';
import { showsTiles } from './tiles.js';
import { moveView } from './zoom-motion.js';

// The view moves out to show the copies round the picture, and back in to it.
export function toggleTiles() {
  const doc = activeDoc();
  if (!doc?.pixels || !doc.view) {
    return;
  }

  doc.tiled = !showsTiles(doc);
  update({ mode: 'pixel' });
  moveView(doc, fittedView(doc));
}
