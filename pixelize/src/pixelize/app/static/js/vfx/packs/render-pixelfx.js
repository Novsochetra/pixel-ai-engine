import { makeBuffer } from '../../pixels.js';

const root = new URL('./pixelfx/', import.meta.url);
let core;
const loaded = new Map();
const DEFAULTS = { fps: 30, bg: 'dark', loop: false, duration: 1, options: {} };

const loadCore = () => (core ??= import(new URL('core/index.js', root).href));

async function loadEffect(id) {
  if (!loaded.has(id)) {
    const [engine, mod] = await Promise.all([loadCore(), import(new URL(`fx/${id}.js`, root).href)]);
    loaded.set(id, { engine, mod: { ...mod, meta: { ...DEFAULTS, ...mod.meta } } });
  }

  return loaded.get(id);
}

function fadeEdges({ w, h, light }) {
  const edge = 8;
  for (let y = 0; y < h; y++) {
    const nearY = Math.min(y, h - 1 - y);
    for (let x = 0; x < w; x++) {
      const distance = Math.min(nearY, x, w - 1 - x);
      if (distance >= edge) {
        x = w - 1 - edge;
        continue;
      }

      const index = y * w + x;
      const value = light[index];
      if (!(value & 0xffffff)) continue;

      const ratio = (distance + 0.5) / edge;
      const keep = ratio * ratio * (3 - 2 * ratio);
      const fade = (shift) => Math.round(((value >>> shift) & 255) * keep) << shift;
      light[index] = (value & 0xff000000) | fade(0) | fade(8) | fade(16);
    }
  }
}

function paste(strip, rgba, frame, w, h) {
  const stride = strip.width * 4;
  for (let y = 0; y < h; y++) {
    strip.data.set(rgba.subarray(y * w * 4, (y + 1) * w * 4), y * stride + frame * w * 4);
  }
}

export async function render(recipe, thumb = false) {
  const { engine, mod } = await loadEffect(recipe.id);
  const [w, h] = mod.meta.size;
  const [x, y] = mod.meta.origin ?? [w / 2, h / 2];
  const frames = thumb ? 1 : recipe.count;
  const strip = makeBuffer(w * frames, h);
  const frame = engine.createFrame(w, h);
  const rgba = new Uint8ClampedArray(w * h * 4);
  const effect = engine.createFx(mod, { x, y });
  const step = recipe.loop ? recipe.duration / recipe.count : recipe.duration / Math.max(1, recipe.count - 1);
  const fades = w < 320 || Math.abs(w / h - 16 / 9) >= 0.05;
  if (thumb) effect.update(recipe.duration * 0.35);
  for (let i = 0; i < frames; i++) {
    if (i > 0) effect.update(step);
    engine.clearFrame(frame);
    effect.draw(frame);
    if (fades) fadeEdges(frame);
    paste(strip, engine.composite(frame, rgba, null), i, w, h);
  }

  return strip;
}
