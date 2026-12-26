import assert from 'node:assert/strict';
import { beforeEach, describe, it } from 'node:test';
import { state } from '../../src/pixelize/app/static/js/store.js';
import { landing, tileRects } from '../../src/pixelize/app/static/js/tiles.js';
import { beginStroke, continueStroke } from '../../src/pixelize/app/static/js/tools.js';
import { docOf, rowsOf, sheetOf } from './art.js';

const RED = [200, 30, 30, 255];

describe('a picture repeated as a tile', () => {
  beforeEach(() => {
    state.mode = 'pixel';
  });

  it('takes a tool used on a copy to the same place in the picture', () => {
    const doc = docOf(['____', '____'], { tiled: true });

    assert.deepEqual(landing(doc, -1, -1), { x: 3, y: 1 });
    assert.deepEqual(landing(doc, 4, 3), { x: 0, y: 1 });
    assert.equal(landing(doc, 8, 0), null);
    assert.equal(landing(doc, -5, 0), null);
  });

  it('draws a line over the seam, not back across the picture', () => {
    const doc = docOf(['______'], { tiled: true });
    beginStroke(doc, 'pencil', { x: 5, y: 0 }, RED);
    continueStroke(doc, 'pencil', { x: 5, y: 0 }, { x: 7, y: 0 }, RED);

    assert.deepEqual(rowsOf(doc.pixels), ['rr___r']);
  });

  it('stays in its own frame on a sheet', () => {
    const doc = Object.assign(sheetOf(['b__b__'], 2), { tiled: true });
    beginStroke(doc, 'pencil', { x: 4, y: 0 }, RED);

    assert.deepEqual(rowsOf(doc.pixels), ['br_b__']);
  });

  it('is off where the copies do not show', () => {
    const doc = docOf(['____']);
    assert.equal(landing(doc, -1, 0), null);

    doc.tiled = true;
    state.mode = 'split';
    assert.equal(landing(doc, -1, 0), null);
  });

  it('leaves no gap between the copies at any zoom', () => {
    const rects = tileRects({ x: 10.4, y: 3.3, width: 33.33, height: 7.7 });

    assert.equal(rects.length, 9);
    for (const row of [0, 3, 6]) {
      assert.equal(rects[row].x + rects[row].width, rects[row + 1].x);
      assert.equal(rects[row + 1].x + rects[row + 1].width, rects[row + 2].x);
    }

    assert.equal(rects[0].y + rects[0].height, rects[3].y);
  });
});
