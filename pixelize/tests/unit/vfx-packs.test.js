import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { packById, renderPack } from '../../src/pixelize/app/static/js/vfx/packs/engine.js';
import { packs } from '../../src/pixelize/app/static/js/vfx/packs/meta.js';

const ink = (buffer) => buffer.data.some((value, index) => index % 4 === 3 && value > 0);

test('FX packs list bounded, unique effects', () => {
  assert.deepEqual(packs.map((pack) => pack.id), ['pixelfx', 'codex']);
  for (const pack of packs) {
    const ids = pack.effects.map((effect) => effect.id);
    assert.equal(new Set(ids).size, ids.length);
    for (const effect of pack.effects) {
      assert.ok(effect.id && effect.name && effect.category);
      assert.ok(effect.width > 0 && effect.height > 0);
      assert.ok(effect.count >= 4 && effect.count <= 32);
      assert.ok(effect.fps > 0 && effect.duration > 0);
      assert.equal(typeof effect.loop, 'boolean');
    }
  }
});

test('pixelfx renders a strip and a thumbnail', async () => {
  const pack = packById('pixelfx');
  const effect = pack.effects.find((item) => item.id === 'fire/torch');
  const recipe = { effect: 'pack', pack: 'pixelfx', ...effect };
  const strip = await renderPack(recipe);
  assert.equal(strip.width, effect.width * effect.count);
  assert.equal(strip.height, effect.height);
  assert.ok(ink(strip));
  const thumb = await renderPack(recipe, true);
  assert.equal(thumb.width, effect.width);
  assert.equal(thumb.height, effect.height);
  assert.ok(ink(thumb));
});

test('codex renders a strip and a thumbnail', async () => {
  globalThis.window = globalThis;
  globalThis.document = {
    createElement: () => ({}),
    head: {
      append(script) {
        new Function(readFileSync(fileURLToPath(script.src), 'utf8'))();
        script.onload();
      },
    },
  };
  const pack = packById('codex');
  const effect = pack.effects[0];
  const recipe = { effect: 'pack', pack: 'codex', ...effect };
  const strip = await renderPack(recipe, true);
  assert.equal(strip.width, effect.width);
  assert.equal(strip.height, effect.height);
  assert.ok(ink(strip));
  const full = await renderPack(recipe);
  assert.equal(full.width, effect.width * effect.count);
  assert.ok(ink(full));
});

test('renderPack rejects unknown packs', async () => {
  await assert.rejects(() => renderPack({ effect: 'pack', pack: 'missing' }));
});
