import { instructions } from '../studio/context.js';
import { pngUrl } from '../decode.js';
import { state } from '../store.js';

// What an agent hears about an open picture.

export const summary = (doc) => ({
  studio: instructions(doc),
  picture: doc.id,
  name: doc.name,
  width: doc.pixels.width,
  height: doc.pixels.height,
  version: doc.version,
  showing: doc.id === state.activeId,
  openedBy: doc.opened?.by ?? null,
});

export const withPixels = (doc) => ({ ...summary(doc), png: pngUrl(doc.pixels) });
