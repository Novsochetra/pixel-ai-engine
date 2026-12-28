import assert from 'node:assert/strict';
import { describe, it } from 'node:test';
import { isGrown, originalUnder } from '../../src/pixelize/app/static/js/original.js';

const size = (width, height) => ({ width, height });
const FRAME = { x: 50, y: 0, width: 50, height: 70 };
const RECT = { x: 10, y: 20, width: 100, height: 140 };

describe('the original under the pixel art', () => {
  it('shows the same part of a sheet', () => {
    const doc = { original: size(400, 280), pixels: size(100, 70) };

    assert.equal(isGrown(doc), false);
    assert.deepEqual(originalUnder(doc, FRAME, RECT), { part: { x: 200, y: 0, width: 200, height: 280 }, rect: RECT });
  });

  it('shows all of a single figure under a frame added to it', () => {
    const doc = { original: size(200, 280), pixels: size(100, 70) };

    assert.equal(isGrown(doc), true);
    assert.deepEqual(originalUnder(doc, FRAME, RECT), { part: { x: 0, y: 0, width: 200, height: 280 }, rect: RECT });
  });

  it('is not stretched when it has another shape than the frame', () => {
    const doc = { original: size(400, 140), pixels: size(100, 70) };

    assert.deepEqual(originalUnder(doc, FRAME, RECT).rect, { x: 10, y: 72.5, width: 100, height: 35 });
  });

  it('allows for a side rounded when it was pixelized', () => {
    assert.equal(isGrown({ original: size(1254, 90), pixels: size(100, 8) }), false);
    assert.equal(isGrown({ original: size(90, 1254), pixels: size(8, 100) }), false);
  });
});
