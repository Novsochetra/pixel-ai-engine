import assert from 'node:assert/strict';
import { test } from 'node:test';
import { design, generate, presets } from '../../src/pixelize/app/static/js/vfx/design.js';
import { framesOf, openSheet } from '../../src/pixelize/app/static/js/player/sheet.js';
import { paint } from '../../src/pixelize/app/static/js/pixels.js';
import { pageAt } from '../../src/pixelize/app/static/js/pages.js';

test('VFX Studio has a direct page', () => {
  assert.equal(pageAt('#vfx').page, 'vfx');
});

test('blank sheets retain every frame before and after a stroke or reopening the same grid', () => {
  const doc = { version: 1, pixels: generate(design({ effect: 'blank', count: 16 })) };
  assert.equal(doc.pixels.data.some(Boolean), false);
  openSheet(doc, { columns: 16, rows: 1, keepEmpty: true, once: true, fps: 24 });
  assert.equal(framesOf(doc).length, 16);
  paint(doc.pixels, 4, 2, [255, 0, 0, 255]);
  doc.version++;
  openSheet(doc, { columns: 16, rows: 1 });
  assert.equal(framesOf(doc).length, 16);
  assert.equal(doc.sheet.grid.once, true);
  assert.equal(doc.sheet.grid.fps, 24);
});

test('presets reproduce their frames from saved parameters', () => {
  for (const preset of presets) {
    const d = design(preset);
    const pixels = generate(d);
    assert.ok(pixels.data.some(Boolean));
    assert.deepEqual(generate(design(JSON.parse(JSON.stringify(d)))), pixels);
  }
});

test('particle inputs are bounded and opacity covers trails and glow', () => {
  const d = design({ effect: 'particles', opacity: 0, glow: 4, trail: 6 });
  assert.equal(generate(d).data.some(Boolean), false);
  assert.throws(() => design({ ...d, count: 1e9 }));
  assert.throws(() => design({ ...d, particles: 65 }));
  assert.throws(() => design({ ...d, shape: 'missing' }));
});
