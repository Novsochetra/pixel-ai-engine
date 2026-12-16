import assert from 'node:assert/strict';
import { describe, it } from 'node:test';
import { colourAt, floodFill, line, makeBuffer, paint, paletteOf, replaceColour, scaleUp, snapToPalette } from '../../src/pixelize/app/static/js/pixels.js';

const RED = [200, 30, 30, 255];
const BLUE = [30, 30, 200, 255];
const BLACK = [0, 0, 0, 255];

function picture(rows) {
  const colours = { r: RED, b: BLUE, k: BLACK, '.': [0, 0, 0, 0] };
  const buffer = makeBuffer(rows[0].length, rows.length);
  rows.forEach((row, y) => [...row].forEach((name, x) => paint(buffer, x, y, colours[name])));

  return buffer;
}

describe('pixels', () => {
  it('fills only the area it starts in, four ways, so a diagonal gap holds', () => {
    const buffer = picture(['rrk', 'rkr', 'krr']);

    assert.equal(floodFill(buffer, 0, 0, BLUE), 3);
    assert.deepEqual(colourAt(buffer, 1, 0), BLUE);
    assert.deepEqual(colourAt(buffer, 2, 2), RED);
  });

  it('fills nothing when the area already has the colour', () => {
    assert.equal(floodFill(picture(['rr']), 0, 0, RED), 0);
  });

  it('lists the colours most used first, leaving clear pixels out', () => {
    const palette = paletteOf(picture(['rrb', 'r..']));

    assert.deepEqual(palette.map(({ colour, count }) => [colour, count]), [[RED, 3], [BLUE, 1]]);
  });

  it('replaces one colour everywhere', () => {
    const buffer = picture(['rbr', 'brb']);

    assert.equal(replaceColour(buffer, RED, BLACK), 3);
    assert.deepEqual(paletteOf(buffer).map(({ colour }) => colour), [BLACK, BLUE]);
  });

  it('moves every colour to the nearest one of a shared palette', () => {
    const buffer = picture(['rb']);
    paint(buffer, 0, 0, [220, 40, 40, 255]);

    snapToPalette(buffer, [RED, BLUE]);

    assert.deepEqual(colourAt(buffer, 0, 0), RED);
    assert.deepEqual(colourAt(buffer, 1, 0), BLUE);
  });

  it('scales up by whole pixels', () => {
    const bigger = scaleUp(picture(['rb']), 3);

    assert.equal(bigger.width, 6);
    assert.deepEqual(colourAt(bigger, 2, 2), RED);
    assert.deepEqual(colourAt(bigger, 3, 0), BLUE);
  });

  it('draws a line with no gaps between two points', () => {
    assert.deepEqual(line(0, 0, 3, 1), [[0, 0], [1, 0], [2, 1], [3, 1]]);
    assert.deepEqual(line(2, 2, 2, 2), [[2, 2]]);
  });
});
