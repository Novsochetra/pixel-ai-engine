import { hexOf } from '../colour.js';
import { colourAt, paletteOf } from '../pixels.js';
import { within } from '../player/sheet.js';

export function lockPalette(doc) {
  const colours = paletteOf(doc.pixels).map(({ colour }) => hexOf(colour));
  if (!colours.length || colours.length > 256) {
    throw new Error('Start with a picture containing 1 to 256 colours.');
  }

  doc.allowed = colours;
}

export function checkPixels(doc, next) {
  if (doc.character?.locked) throw new Error('Character layer locked by the artist.');
  if (doc.character?.silhouette) {
    const before = doc.pixels.data;
    for (let i = 3; i < before.length; i += 4) {
      if (before[i] !== next.data[i]) throw new Error('This character silhouette is locked. Only recolour existing pixels.');
    }
  }
  if (!doc.locks?.length && !doc.allowed) {
    return;
  }

  const { width, height, data } = doc.pixels;
  if (next.width !== width || next.height !== height) {
    throw new Error('This picture has AI locks. Ask the artist before resizing.');
  }

  const allowed = new Set(doc.allowed);
  for (let i = 0; i < data.length; i += 4) {
    if (data[i] === next.data[i] && data[i + 1] === next.data[i + 1]
        && data[i + 2] === next.data[i + 2] && data[i + 3] === next.data[i + 3]) {
      continue;
    }

    const x = (i / 4) % width;
    const y = Math.floor(i / 4 / width);
    if (doc.locks?.some((area) => within(area, x, y))) {
      throw new Error(`Protected pixel at ${x},${y}. Nothing drawn.`);
    }

    const colour = hexOf(colourAt(next, x, y));
    if (doc.allowed && next.data[i + 3] && !allowed.has(colour)) {
      throw new Error(`${colour} is outside the locked palette. Nothing drawn.`);
    }
  }
}

export function checkStructure(doc) {
  if (doc.locks?.length || doc.allowed || doc.rounds) {
    throw new Error('AI locks or review rounds are active. Leave structural changes and global undo to the artist.');
  }
}
