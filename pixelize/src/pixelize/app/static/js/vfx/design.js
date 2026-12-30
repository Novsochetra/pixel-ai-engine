import { makeBuffer } from '../pixels.js';
import { makeEffect, tints } from '../studio/effects.js';
import { emit, ranges } from './particles.js';

export const choices = {
  size: [16, 32, 48, 64], fps: [4, 6, 8, 10, 12, 15, 20, 24, 30], shape: ['point', 'ring', 'line'],
};
export const presets = [
  { name: 'Starburst', effect: 'particles', speed: 67, radius: 1, lifetime: 100, trail: 3, colour: '#fff1b1', endColour: '#ff5540', loop: false },
  { name: 'Frost ring', effect: 'particles', shape: 'ring', area: 31, speed: 8, gravity: -5, particles: 44, radius: 1, colour: '#bcffff', endColour: '#478aff' },
  { name: 'Healing rain', effect: 'particles', shape: 'line', area: 36, spread: 12, gravity: 0, colour: '#47d992', endColour: '#edffbf' },
  { name: 'Arcane dust', effect: 'particles', shape: 'ring', area: 24, spread: 280, speed: 32, gravity: -18, particles: 40, radius: 1, colour: '#eabaff', endColour: '#7722ff' },
  ...Object.keys(tints).map((effect) => ({ effect, name: effect[0].toUpperCase() + effect.slice(1) })),
];

export function design(options) {
  const { effect, count = 8, size = 32, fps = 12, shape = 'point', seed = 17, loop = true } = options;
  const { colour = tints[effect] ?? '#fff7ff', endColour = '#9f5aff' } = options;
  const valid = (n, min, max) => Number.isInteger(n) && n >= min && n <= max;
  if (!['blank', 'particles', ...Object.keys(tints)].includes(effect) || typeof loop !== 'boolean'
      || !valid(count, 4, 16) || !valid(seed, 1, 9999) || !choices.size.includes(size)
      || !choices.fps.includes(fps) || !choices.shape.includes(shape)
      || ![colour, endColour].every((c) => /^#[a-f0-9]{6}$/i.test(c))) {
    throw new Error('Choose a valid effect, colour, frame size and timing.');
  }
  const result = { effect, count, size, fps, shape, seed, loop, colour, endColour };
  for (const [key, [label, min, max, initial]] of Object.entries(ranges)) {
    const value = options[key] ?? initial;
    if (!valid(value, min, max)) throw new Error(`${label} must be between ${min} and ${max}.`);
    result[key] = value;
  }
  return result;
}

export function generate(d) {
  if (d.effect === 'blank') return makeBuffer(d.size * d.count, d.size);
  if (d.effect === 'particles') return emit(d);
  return makeEffect(d);
}
