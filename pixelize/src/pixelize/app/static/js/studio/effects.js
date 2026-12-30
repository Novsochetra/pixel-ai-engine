import { rgbOf } from '../colour.js';
import { makeBuffer, paint } from '../pixels.js';

export const tints = { fire: '#ff7026', sparks: '#ffb02e', smoke: '#8986a2', lightning: '#538dff' };
const turn = 2 * Math.PI;
const wave = (n) => Math.sin(turn * n);

function ramp(hex) {
  const colour = rgbOf(hex);
  return [-0.58, -0.28, 0, 0.5, 0.9].map((amount) =>
    colour.map((v, i) => i === 3 ? 255 : Math.round(v + (amount < 0 ? v : 255 - v) * amount)));
}

// Coordinates run from 0 to 32 in each cell, with the pixel centre at the sample.
function fire(x, y, t) {
  const h = (28 - y) / 25;
  const dx = x - 16 - h * (3 * wave(t + h) + 1.5 * wave(2 * t + h));
  const edge = 8.8 * Math.sqrt(Math.max(0, 1 - (h - 0.32) ** 2 * 1.9)) * (1 - h);
  for (let i = 0; i < 3; i++) {
    const age = (t + i * 0.36) % 1;
    const drift = (i === 1 ? -1 : 1) * (6 + 4 * wave(age / 2 + i));
    if (Math.abs(x - 16 - drift) + Math.abs(y - 19 + age * 17) * 0.65 < 1.35 - age) {
      return Math.floor(3 - age * 2);
    }
  }
  const tongue = 2.6 - Math.abs(dx - 5 + h * 4) - Math.abs(h - 0.44 - 0.1 * wave(t)) * 6;
  const d = Math.max(tongue, edge - Math.abs(dx) + h * 2 * wave(2 * t + h + x / 9));
  if (h < 0 || h > 1 || d < 0 || (h < 0.13 && dx * dx > 410 * h)) {
    return -1;
  }

  return Math.min(4, Math.floor(d / 1.6));
}

function sparks(x, y, t) {
  let shade = -1;
  for (let i = 0; i < 12; i++) {
    const age = (t + i * 0.382) % 1;
    const dx = x - 16 - 14 * wave(i * 0.41 + 0.08) * age;
    const dy = y - 27 + (26 + 6 * wave(i * 0.27)) * age - 8 * age ** 2;
    if (Math.abs(dx) + Math.abs(dy) * 0.65 < 1.4 - age * 0.8) {
      shade = Math.max(shade, Math.floor(4.99 * (1 - age)));
    }
  }

  return shade;
}

function smoke(x, y, t) {
  let shade = -1;
  for (let i = 0; i < 7; i++) {
    const age = (t + i / 7) % 1;
    const dx = x - 16 - wave(i * 0.39 + age * 0.6) * 8 * age;
    const dy = y - 28 + age * 25;
    const r = 2 + 5.8 * Math.sin(age * Math.PI) - 2 * age;
    if (dx * dx + dy * dy < r * r) {
      const inner = (dx - r * 0.28) ** 2 + (dy - r * 0.32) ** 2;
      const highlight = (dx + r * 0.3) ** 2 + (dy + r * 0.4) ** 2;
      const tone = highlight < 0.14 * r * r ? 3 : inner < 0.9 * r * r ? 1 : 2;
      shade = Math.max(shade, tone - (age > 0.75 ? 1 : 0));
    }
  }

  return shade;
}

function lightning(x, y, t) {
  if (y < 1 || y > 31) {
    return -1;
  }

  const offset = (v) => 5 * wave(v * 0.37 + t * 3) + 2 * wave(v * 0.8 - t * 2);
  const k = Math.floor(y / 4);
  const dx = x - 16 - offset(k) - (offset(k + 1) - offset(k)) * (y / 4 - k);
  const fork = x - 16 - offset(3) - (y - 12) * 0.86 - wave(y / 4);
  const d = Math.min(Math.abs(dx), y > 12 && y < 23 ? Math.abs(fork) + 0.9 : Infinity);
  return d < 1.12 ? 4 : d < 2 ? 2 : d < 3 + wave(t * 2) ? 0 : -1;
}

export function makeEffect({ effect, size = 32, count = 8, colour = tints[effect] }) {
  if (!Object.hasOwn(tints, effect) || ![16, 32, 48, 64].includes(size) || !Number.isInteger(count)
      || count < 4 || count > 16 || !/^#[0-9a-f]{6}$/i.test(colour)) {
    throw new Error('Choose an effect, size, 4–16 frames and a hex colour.');
  }

  const sample = { fire, sparks, smoke, lightning }[effect];
  const palette = ramp(colour);
  const pixels = makeBuffer(size * count, size);
  for (let f = 0; f < count; f++) {
    for (let y = 0; y < size; y++) {
      for (let x = 0; x < size; x++) {
        const shade = sample((x + 0.5) * 32 / size, (y + 0.5) * 32 / size, f / count);
        if (shade >= 0) {
          paint(pixels, x + f * size, y, palette[shade]);
        }
      }
    }
  }

  return pixels;
}
