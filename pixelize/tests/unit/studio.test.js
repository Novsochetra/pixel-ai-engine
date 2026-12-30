import assert from 'node:assert/strict';
import { test } from 'node:test';
import { createHistory } from '../../src/pixelize/app/static/js/history.js';
import { colourAt, copyBuffer, makeBuffer, paint } from '../../src/pixelize/app/static/js/pixels.js';
import { openSheet, framesOf } from '../../src/pixelize/app/static/js/player/sheet.js';
import { checks } from '../../src/pixelize/app/static/js/studio/checks.js';
import { instructions } from '../../src/pixelize/app/static/js/studio/context.js';
import { makeEffect, tints } from '../../src/pixelize/app/static/js/studio/effects.js';
import { checkPixels, lockPalette } from '../../src/pixelize/app/static/js/studio/guard.js';
import { decide, nextRound, track } from '../../src/pixelize/app/static/js/studio/rounds.js';

const red = [255, 0, 0, 255];
const blue = [0, 0, 255, 255];

test('an AI edit is all or nothing across protected and off-palette pixels', () => {
  const doc = { pixels: makeBuffer(4, 4), locks: [{ x: 2, y: 2, width: 1, height: 1 }] };
  paint(doc.pixels, 1, 1, red);
  lockPalette(doc);
  const next = copyBuffer(doc.pixels);
  paint(next, 0, 1, red);
  checkPixels(doc, next);
  paint(next, 2, 2, red);
  assert.throws(() => checkPixels(doc, next), /Protected pixel/);
  doc.locks = [];
  paint(next, 3, 2, blue);
  assert.throws(() => checkPixels(doc, next), /locked palette/);
});

test('reject latest or all, preserving hand edits and review after structured clone', () => {
  const doc = { pixels: makeBuffer(4, 4), history: createHistory(), version: 0 };
  nextRound(doc);
  const first = copyBuffer(doc.pixels);
  paint(first, 1, 1, red);
  paint(first, 0, 0, red);
  track(doc, first, 'Codex');
  doc.pixels = first;
  nextRound(doc, 'Cooler');
  assert.equal(instructions(doc).feedback, 'Cooler');
  const next = copyBuffer(first);
  paint(next, 1, 1, blue);
  track(doc, next, 'Claude');
  doc.pixels = next;
  doc.rounds = structuredClone(doc.rounds);
  paint(next, 0, 0, blue);
  decide(doc, 'last');
  assert.deepEqual(colourAt(doc.pixels, 1, 1), red);
  assert.equal(decide(doc, 'reject'), 1);
  assert.deepEqual(colourAt(doc.pixels, 0, 0), blue);
  assert.equal(colourAt(doc.pixels, 1, 1)[3], 0);
});

test('isolated pixels, alpha, palette and animation jumps are frame-local', () => {
  const doc = { pixels: makeBuffer(16, 8), version: 1, allowed: ['#ff0000'] };
  paint(doc.pixels, 7, 0, red);
  paint(doc.pixels, 8, 0, [0, 0, 255, 128]);
  paint(doc.pixels, 8, 6, blue);
  openSheet(doc, { columns: 2, rows: 1 });
  const { counts } = checks(doc);
  assert.equal(counts['Isolated pixel'], 3);
  assert.equal(counts['Partial alpha'], 1);
  assert.equal(counts['Outside palette'], 2);
  assert.equal(counts['Baseline jump'], 2);
});

for (const effect of Object.keys(tints)) {
  test(effect + ' has editable frames and binary alpha', () => {
    const pixels = makeEffect({ effect });
    const doc = { pixels, version: 1 };
    openSheet(doc, { columns: 8, rows: 1 });
    assert.equal(framesOf(doc).length, 8);
    const alphas = new Set(pixels.data.filter((_, i) => i % 4 === 3));
    assert.deepEqual(alphas, new Set([0, 255]));
  });
}
