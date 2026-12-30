import assert from 'node:assert/strict';
import { test } from 'node:test';
import { addAnimation, buffer, character, context, layer, locate } from '../../src/pixelize/app/static/js/characters/model.js';
import { sample } from '../../src/pixelize/app/static/js/characters/sample.js';
import { effectFrame } from '../../src/pixelize/app/static/js/characters/compose.js';
import { fitted } from '../../src/pixelize/app/static/js/characters/effects.js';
import { checkPixels } from '../../src/pixelize/app/static/js/studio/guard.js';
import { copyBuffer, paint } from '../../src/pixelize/app/static/js/pixels.js';
import { pageAt } from '../../src/pixelize/app/static/js/pages.js';

test('state directions, timing and wearable layers are independent', () => {
  assert.equal(pageAt('#characters').page, 'characters');
  const actor = character({ character: 'Blue', directions: 8 });
  const a = addAnimation(actor, { animation: 'Walk', count: 8, directions: 4 });
  assert.equal(actor.animations[0].tracks.length, 8);
  assert.equal(a.tracks.length, 4);
  a.tracks[0].frames[0].ms = 220;
  assert.equal(a.tracks[1].frames[0].ms, 100);
  const sword = layer('Sword');
  a.tracks[0].layers.push(sword);
  assert.equal(locate([actor], sword.id).animation, a);
  assert.equal(buffer(locate([actor], sword.id)).width, 256);
  assert.throws(() => addAnimation(actor, { animation: 'Walk', count: 2 }));
  assert.throws(() => addAnimation(actor, { animation: 'Run', count: 33 }));
});

test('the starter contains independent body and scarf animations', () => {
  const actor = character({ character: 'Scout' });
  sample(actor);
  assert.equal(context(actor).part.name, 'Body');
  assert.equal(actor.animations[1].count, 8);
  for (const animation of actor.animations) {
    for (const part of animation.tracks[0].layers) assert.ok(part.pixels.data.some(Boolean));
  }
});

test('locking the silhouette permits recolouring and refuses alpha edits', () => {
  const pixels = buffer(context(character({ character: 'Dawn' })));
  paint(pixels, 1, 1, [200, 0, 50, 255]);
  const doc = { pixels, character: { silhouette: true } };
  const next = copyBuffer(pixels);
  paint(next, 1, 1, [0, 0, 0, 255]);
  checkPixels(doc, next);
  paint(next, 0, 1, [0, 0, 0, 255]);
  assert.throws(() => checkPixels(doc, next), /silhouette/);
  doc.character.locked = true;
  assert.throws(() => checkPixels(doc, next), /layer locked/);
});

test('wide effects are contained and centred without stretching', () => {
  assert.deepEqual(fitted(240, 150, 32), { w: 32, h: 20, x: 0, y: 6 });
  assert.deepEqual(fitted(10, 40, 32), { w: 8, h: 32, x: 12, y: 0 });
});

test('effect timing follows accumulated character frame durations', () => {
  assert.equal(effectFrame([50, 120, 30], 60, false), 1);
  assert.equal(effectFrame([50, 120, 30], 200, false), -1);
  assert.equal(effectFrame([50, 120, 30], 200, true), 0);
});

test('PNG crops keep the exact translucent RGBA bytes used by the strip', async () => {
  const { inflateSync } = await import('node:zlib');
  const { pngBytes } = await import('../../src/pixelize/app/static/js/characters/png.js');
  const pixels = { width: 2, height: 1, data: Uint8ClampedArray.of(0, 0, 0, 0, 123, 50, 77, 52) };
  const full = await pngBytes(pixels);
  const frame = await pngBytes(pixels, 1, 1);
  const row = (png) => inflateSync(png.subarray(41, png.length - 16));
  assert.deepEqual([...row(frame)], [0, 123, 50, 77, 52]);
  assert.deepEqual(row(frame).subarray(1), row(full).subarray(5));
});
