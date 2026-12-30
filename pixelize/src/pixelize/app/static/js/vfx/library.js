import { bufferFromUrl, pngUrl } from '../decode.js';
import { shownDuration } from '../player/timing.js';
import { state } from '../store.js';
import { choices, design, generate } from './design.js';
import { renderPack } from './packs/engine.js';

const prefix = 'pixelize.vfx.1.';

export function library() {
  return Object.keys(localStorage).filter((key) => key.startsWith(prefix))
    .map((key) => JSON.parse(localStorage.getItem(key))).sort((a, b) => a.name.localeCompare(b.name));
}

export function save(name, recipe, replacing = false) {
  const title = name?.trim();
  if (!title || title.length > 60) throw new Error('Enter a name of 1–60 characters.');
  if (!replacing && localStorage.getItem(prefix + title)) throw new Error('Name already used. Choose a new name for this copy.');
  localStorage.setItem(prefix + title, JSON.stringify({ ...recipe, name: title }));
  window.dispatchEvent(new Event('vfx-saved'));
  return title;
}

export function snapshot(doc) {
  const { height: size, width } = doc.pixels;
  const count = width / size;
  if (!choices.size.includes(size) || !Number.isInteger(count) || count < 4 || count > 16
      || doc.sheet?.grid.rows !== 1 || doc.sheet.grid.columns !== count) {
    throw new Error('Open Frames on one row of 4–16 square cells, each 16, 32, 48 or 64 px.');
  }
  const ms = Array.from({ length: count }, (_, i) =>
    shownDuration(doc, { x: size * i, y: 0 }) ?? Math.round(1000 / (doc.sheet.grid.fps ?? state.fps)));
  return { effect: 'sheet', png: pngUrl(doc.pixels), size, count, ms, loop: !doc.sheet.grid.once };
}

export async function resolveEffect(options) {
  const recipe = options.effect === 'saved' ? library().find((d) => d.name === options.name) : options;
  if (!recipe) throw new Error('Choose an existing design from My VFX.');
  if (recipe.effect === 'pack') {
    return { recipe, pixels: await renderPack(recipe) };
  }
  if (recipe.effect === 'sheet' && options.effect === 'saved' && recipe.png.startsWith('data:image/png;base64,')) {
    return { recipe, pixels: await bufferFromUrl(recipe.png) };
  }
  const d = design(recipe);
  return { recipe: d, pixels: generate(d) };
}
