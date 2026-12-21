import assert from 'node:assert/strict';
import { describe, it } from 'node:test';
import { drawSteps } from '../../src/pixelize/app/static/js/claude/steps.js';
import { hexOf } from '../../src/pixelize/app/static/js/colour.js';
import { colourAt, makeBuffer } from '../../src/pixelize/app/static/js/pixels.js';

const NAMES = { '#ff0000': 'r', '#0000ff': 'b' };
const KEY = { r: '#ff0000', b: '#0000ff' };

function rowsOf(buffer) {
  return Array.from({ length: buffer.height }, (_, y) =>
    Array.from({ length: buffer.width }, (_, x) => {
      const colour = colourAt(buffer, x, y);

      return colour[3] ? NAMES[hexOf(colour)] : '_';
    }).join(''));
}

const picture = (rows) => drawSteps(makeBuffer(rows[0].length, rows.length), [{ do: 'stamp', at: [0, 0], rows, key: KEY }]);

describe('the steps Claude draws with', () => {
  it('stamps letters, leaving dots alone and clearing underscores', () => {
    const drawn = drawSteps(picture(['rrr', 'rrr']), [{ do: 'stamp', at: [1, 0], rows: ['b.', '_b'], key: KEY }]);

    assert.deepEqual(rowsOf(drawn), ['rbr', 'r_b']);
  });

  it('draws pixels, lines and rectangles, both ends included', () => {
    const drawn = drawSteps(makeBuffer(5, 4), [
      { do: 'rectangle', colour: '#ff0000', area: [0, 0, 3, 2], outline: true },
      { do: 'line', colour: '#0000ff', from: [4, 0], to: [4, 3] },
      { do: 'pixels', colour: '#0000ff', points: [[0, 3]] },
    ]);

    assert.deepEqual(rowsOf(drawn), ['rrrrb', 'r__rb', 'rrrrb', 'b___b']);
  });

  it('fills an area, and clears with "clear"', () => {
    assert.deepEqual(rowsOf(drawSteps(picture(['rrb', 'rbr']), [{ do: 'fill', colour: 'clear', at: [0, 0] }])), ['__b', '_br']);
  });

  it('swaps two colours at once, only in the area given', () => {
    const colours = { '#ff0000': '#0000ff', '#0000FF': '#ff0000' };

    assert.deepEqual(rowsOf(drawSteps(picture(['rb', 'rb']), [{ do: 'recolour', colours }])), ['br', 'br']);
    assert.deepEqual(rowsOf(drawSteps(picture(['rb', 'rb']), [{ do: 'recolour', colours, area: [0, 1, 9, 9] }])), ['rb', 'br']);
  });

  it('leaves out what falls outside the picture', () => {
    const drawn = drawSteps(makeBuffer(2, 2), [
      { do: 'rectangle', colour: '#ff0000', area: [1, 1, 1e9, 1e9] },
      { do: 'pixels', colour: '#0000ff', points: [[-1, 0], [2, 0]] },
    ]);

    assert.deepEqual(rowsOf(drawn), ['__', '_r']);
  });

  it('draws nothing when a step is wrong, and says which and why', () => {
    const buffer = picture(['rr']);
    const good = { do: 'pixels', colour: '#0000ff', points: [[0, 0]] };
    const wrong = [
      [{ do: 'fill', colour: 'red', at: [0, 0] }, /Step 2: a colour is "#rrggbb" or "clear", not "red"/],
      [{ do: 'fill', colour: 'clear', at: [5, 0] }, /outside the picture of 2x1/],
      [{ do: 'line', colour: 'clear', from: [0, 0.5], to: [1, 0] }, /"from" needs 2 whole numbers/],
      [{ do: 'stamp', at: [0, 0], rows: ['z'], key: KEY }, /no colour for the letter "z"/],
      [{ do: 'constructor' }, /"do" is one of pixels, line/],
      [null, /"do" is one of/],
    ];

    for (const [step, reason] of wrong) {
      assert.throws(() => drawSteps(buffer, [good, step]), reason);
    }

    assert.deepEqual(rowsOf(buffer), ['rr']);
  });
});
