import { rgbOf } from '../colour.js';
import { makeBuffer } from '../pixels.js';

export const ranges = {
  particles: ['Particles', 1, 64, 26], radius: ['Radius (px)', 1, 5, 2], lifetime: ['Lifetime %', 10, 100, 80],
  area: ['Spawn area %', 0, 50, 8], direction: ['Direction °', 0, 360, 0], spread: ['Spread °', 0, 360, 360],
  speed: ['Speed %', 0, 100, 42], gravity: ['Gravity %', -100, 100, 8],
  opacity: ['Opacity %', 0, 100, 100], glow: ['Glow (px)', 0, 4, 1], trail: ['Trail', 0, 6, 2],
};

function random(seed) {
  let n = seed;
  return () => {
    n = Math.imul(n, 1664525) + 1013904223 >>> 0;
    return n / 4294967296;
  };
}

function spawn(d, roll, i) {
  const angle = (d.direction + (roll() - 0.5) * d.spread) * Math.PI / 180;
  const r = d.area * d.size / 100;
  const speed = d.size * d.speed * (0.5 + roll() * 0.6) / 100;
  const theta = roll() * 2 * Math.PI;
  const x = d.size / 2 + (d.shape === 'line' ? (roll() * 2 - 1) * r : d.shape === 'ring' ? Math.cos(theta) * r : 0);
  const y = d.size / 2 + (d.shape === 'ring' ? Math.sin(theta) * r : 0);
  const life = d.lifetime / 100;
  return { x, y, vx: Math.sin(angle) * speed, vy: -Math.cos(angle) * speed,
    start: d.loop ? i / d.particles : roll() * (1 - life), life };
}

function dot(buffer, centre, radius, rgba) {
  const { x, y, offset, glow } = centre;
  const reach = Math.ceil(radius + glow);
  for (let j = Math.max(0, y - reach); j <= Math.min(buffer.height - 1, y + reach); j++) {
    for (let i = Math.max(0, x - reach); i <= Math.min(buffer.height - 1, x + reach); i++) {
      const dist = Math.hypot(i - x, j - y) - radius;
      const alpha = dist < 0 ? rgba[3] : glow ? rgba[3] * 0.35 * (1 - dist / glow) : 0;
      const index = 4 * (j * buffer.width + offset + i);
      if (alpha > buffer.data[index + 3]) {
        buffer.data.set([rgba[0], rgba[1], rgba[2], alpha], index);
      }
    }
  }
}

function renderParticle(buffer, d, p, frame) {
  const elapsed = frame / (d.loop ? d.count : d.count - 1) - p.start;
  const age = (d.loop ? (elapsed + 1) % 1 : elapsed) / p.life;
  if (age < 0 || age >= 1) return;

  const rgba = d.from.map((v, i) => v + (d.to[i] - v) * age);
  for (let k = d.trail; k >= 0; k--) {
    const t = Math.max(0, age - k * 0.04);
    const x = Math.floor(p.x + p.vx * t);
    const y = Math.floor(p.y + p.vy * t + d.gravity / 100 * d.size * t * t);
    const strength = (1 - age) * (1 - k / (d.trail + 1));
    rgba[3] = 255 * d.opacity / 100 * Math.min(1, strength * 2);
    dot(buffer, { x, y, glow: d.glow, offset: frame * d.size }, Math.max(0.5, d.radius * strength), rgba);
  }
}

export function emit(design) {
  const d = { ...design, from: rgbOf(design.colour), to: rgbOf(design.endColour) };
  const pixels = makeBuffer(d.size * d.count, d.size);
  const roll = random(d.seed);
  for (let i = 0; i < d.particles; i++) {
    const p = spawn(d, roll, i);
    for (let frame = 0; frame < d.count; frame++) {
      renderParticle(pixels, d, p, frame);
    }
  }
  return pixels;
}
