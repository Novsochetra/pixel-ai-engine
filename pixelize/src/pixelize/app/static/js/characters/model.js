import { copyBuffer, makeBuffer } from '../pixels.js';

const unique = () => crypto.randomUUID?.() ?? Array.from(crypto.getRandomValues(new Uint32Array(4))).join('-');

export const directions = { 1: ['S'], 4: ['S', 'W', 'E', 'N'], 8: ['S', 'SW', 'W', 'NW', 'N', 'NE', 'E', 'SE'] };
export const templates = { Idle: 4, Walk: 8, Run: 6, Attack: 6, Jump: 5, Dash: 4, Hurt: 3, Death: 8, Cast: 8 };

export function label(input) {
  if (typeof input !== 'string' || !input.trim() || input.trim().length > 48) throw new Error('Use a name of 1–48 characters.');
  return input.trim();
}

export function layer(name, pixels = null) {
  return { id: unique(), name: label(name), pixels, hidden: false, locked: false, silhouette: false, locks: [], allowed: null, revision: 0 };
}

export function addAnimation(actor, options) {
  const name = label(options.animation);
  const { count, directions: ways = actor.directions } = options;
  if (!Number.isInteger(count) || count < 1 || count > 32 || ![1, 4, 8].includes(ways)) {
    throw new Error('Choose 1–32 frames and 1, 4 or 8 directions.');
  }
  if (actor.animations.some((a) => a.name === name)) throw new Error('This state already exists.');
  const tracks = directions[ways].map((direction) => ({
    direction, layers: [layer('Body')], frames: Array.from({ length: count }, () => ({ ms: 100 })),
    loop: ['Idle', 'Walk', 'Run'].includes(name), effect: null,
  }));
  const animation = { name, count, tracks };
  actor.animations.push(animation);
  return animation;
}

export function character({ character: name, size = 32, directions: ways = 1, count = 4 }) {
  if (!Number.isInteger(size) || size < 8 || size > 128) throw new Error('Choose a size from 8 to 128 px.');
  const actor = { id: unique(), name: label(name), size, directions: ways, animations: [], revision: 0,
    pivotX: Math.floor(size / 2), pivotY: size - 2, ground: size - 2, reference: null };
  addAnimation(actor, { animation: 'Idle', count });
  return actor;
}

export function context(actor, animation = actor.animations[0], track = animation.tracks[0], part = track.layers.find((p) => p.name === 'Body') ?? track.layers[0]) {
  return { actor, animation, track, part };
}

export function locate(actors, id) {
  for (const actor of actors) {
    for (const animation of actor.animations) {
      for (const track of animation.tracks) {
        const part = track.layers.find((one) => one.id === id);
        if (part) return context(actor, animation, track, part);
      }
    }
  }
}

export function buffer({ actor, animation, part }) {
  return part.pixels ? copyBuffer(part.pixels) : makeBuffer(actor.size * animation.count, actor.size);
}

export function describe(a) {
  return { character: a.name, size: a.size, pivot: [a.pivotX, a.pivotY], ground: a.ground,
    animations: a.animations.map(({ name, count, tracks }) => ({
      name, count, directions: tracks.map(({ direction, layers }) => ({
        direction, layers: layers.map(({ name, hidden, locked }) => ({ name, hidden, locked })),
      })),
    })) };
}
