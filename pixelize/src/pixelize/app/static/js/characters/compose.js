import { layerOf } from '../decode.js';
import { makeBuffer } from '../pixels.js';
import { checks } from '../studio/checks.js';
import { openSheet } from '../player/sheet.js';

export function sheet({ actor, animation, track }, effects = true) {
  const size = actor.size;
  const result = layerOf(makeBuffer(size * animation.count, size));
  const brush = result.getContext('2d');
  brush.imageSmoothingEnabled = false;
  for (const part of track.layers) {
    if (!part.hidden && part.pixels) brush.drawImage(layerOf(part.pixels), 0, 0);
  }
  if (effects && track.effect) attach(brush, track.effect, size, track.frames);
  return result;
}

export function effectFrame(ms, elapsed, loop) {
  const duration = ms.reduce((sum, value) => sum + value, 0);
  let t = loop ? elapsed % duration : elapsed;
  for (let i = 0; i < ms.length; i++) {
    if (t < ms[i]) return i;
    t -= ms[i];
  }
  return -1;
}

function attach(brush, effect, size, frames) {
  const { pixels, start, x, y, loop } = effect;
  const image = layerOf(pixels);
  const side = image.height;
  let elapsed = 0;
  for (let i = start; i < frames.length; i++) {
    const frame = effect.ms ? effectFrame(effect.ms, elapsed, loop) : (i - start) % (image.width / side);
    elapsed += frames[i].ms;
    if (frame < 0 || frame * side >= image.width) break;
    brush.save();
    brush.beginPath();
    brush.rect(i * size, 0, size, size);
    brush.clip();
    brush.drawImage(image, frame * side, 0, side, side, i * size + x, y, side, side);
    brush.restore();
  }
}

export function read(canvas) {
  const { width, height } = canvas;
  const { data } = canvas.getContext('2d').getImageData(0, 0, width, height);
  return { width, height, data };
}

function bounds(pixels, i, top, limit) {
  const side = pixels.height;
  let left = side, right = -1, bottom = -1;
  for (let y = top; y < limit; y++) {
    for (let x = 0; x < side; x++) {
      if (!pixels.data[(y * pixels.width + i * side + x) * 4 + 3]) continue;
      left = Math.min(left, x);
      right = Math.max(right, x);
      bottom = y;
    }
  }
  return { width: Math.max(0, right - left + 1), bottom };
}

export function inspect(ctx) {
  const { actor, animation } = ctx;
  const pixels = read(sheet(ctx, false));
  const doc = { pixels, version: 1 };
  openSheet(doc, { columns: animation.count, rows: 1, keepEmpty: true });
  const result = checks(doc);
  const band = Math.ceil(actor.size * 0.4);
  const head = bounds(pixels, 0, 0, band).width;
  for (let i = 0; i < animation.count; i++) {
    const foot = bounds(pixels, i, 0, actor.size).bottom;
    const warn = (type) => {
      result.issues.push({ frame: i + 1, type });
      result.counts[type] = (result.counts[type] ?? 0) + 1;
    };
    if (foot >= 0 && Math.abs(foot + 1 - actor.ground) > 1) warn('Off ground');
    if (head && Math.abs(bounds(pixels, i, 0, band).width - head) > 2) warn('Upper silhouette changed');
  }
  return result;
}
