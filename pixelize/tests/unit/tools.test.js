import assert from 'node:assert/strict';
import { describe, it } from 'node:test';
import { CLEAR } from '../../src/pixelize/app/static/js/colour.js';
import { createHistory } from '../../src/pixelize/app/static/js/history.js';
import { colourAt, makeBuffer, paint } from '../../src/pixelize/app/static/js/pixels.js';
import { beginStroke, continueStroke } from '../../src/pixelize/app/static/js/tools.js';

const RED = [200, 30, 30, 255];
const WHITE = [255, 255, 255, 255];

function doc() {
  const pixels = makeBuffer(4, 4);
  for (let y = 0; y < 4; y += 1) {
    for (let x = 0; x < 4; x += 1) {
      paint(pixels, x, y, WHITE);
    }
  }

  return { pixels, history: createHistory() };
}

describe('tools', () => {
  it('paint a stroke with the pencil as one step of undo', () => {
    const picture = doc();

    assert.equal(beginStroke(picture, 'pencil', { x: 0, y: 0 }, RED).recorded, true);
    continueStroke(picture, 'pencil', { x: 0, y: 0 }, { x: 3, y: 0 }, RED);

    assert.deepEqual(colourAt(picture.pixels, 2, 0), RED);
    assert.deepEqual(colourAt(picture.history.undo(picture.pixels), 2, 0), WHITE);
    assert.equal(picture.history.canUndo(), false);
  });

  it('make pixels clear with the eraser', () => {
    const picture = doc();

    beginStroke(picture, 'eraser', { x: 1, y: 1 }, RED);

    assert.equal(colourAt(picture.pixels, 1, 1)[3], 0);
  });

  it('fill the area, and pick a colour without touching the picture', () => {
    const picture = doc();

    assert.equal(beginStroke(picture, 'fill', { x: 2, y: 2 }, RED).changed, true);
    const picked = beginStroke(picture, 'picker', { x: 0, y: 3 }, WHITE);

    assert.deepEqual(picked.picked, RED);
    assert.equal(picked.changed, false);
    assert.equal(picked.recorded, undefined);
  });

  it('do nothing outside the picture', () => {
    const picture = doc();

    assert.deepEqual(beginStroke(picture, 'pencil', { x: 9, y: 0 }, RED), { changed: false });
    assert.equal(picture.history.canUndo(), false);
  });

  it('erase with the pencil and the fill when the colour is clear, as the right button does', () => {
    const picture = doc();

    beginStroke(picture, 'pencil', { x: 0, y: 0 }, CLEAR);
    assert.equal(colourAt(picture.pixels, 0, 0)[3], 0);

    beginStroke(picture, 'fill', { x: 3, y: 3 }, CLEAR);
    assert.equal(colourAt(picture.pixels, 2, 2)[3], 0);
  });
});
