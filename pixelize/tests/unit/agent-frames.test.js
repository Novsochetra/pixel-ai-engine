import assert from 'node:assert/strict';
import { describe, it } from 'node:test';
import { checkVersion } from '../../src/pixelize/app/static/js/claude/document.js';
import { duplicateCell, frameGrid, partOf, putPart } from '../../src/pixelize/app/static/js/claude/frame-tools.js';
import { createHistory } from '../../src/pixelize/app/static/js/history.js';
import { makeBuffer } from '../../src/pixelize/app/static/js/pixels.js';
import { durationOf, duplicateTiming, setDuration } from '../../src/pixelize/app/static/js/player/timing.js';
import { stepDoc } from '../../src/pixelize/app/static/js/changes.js';

describe('agent frame tools', () => {
  it('rejects stale versions and uneven grids', () => {
    assert.throws(() => checkVersion({ version: 3 }, { expectedVersion: 2 }), /Look again/);
    assert.throws(() => frameGrid(makeBuffer(5, 2), { columns: 2, rows: 1, column: 1 }), /evenly/);
  });

  it('copies a frame and shifts only its row', () => {
    const pixels = makeBuffer(4, 2);
    pixels.data[0] = 11;
    pixels.data[8] = 22;
    pixels.data[16] = 33;
    pixels.data[24] = 44;
    const frame = frameGrid(pixels, { columns: 2, rows: 2, column: 1, row: 1 });
    const { pixels: expanded, frame: copy } = duplicateCell(pixels, frame);

    assert.equal(expanded.width, 6);
    assert.equal(copy.column, 1);
    assert.deepEqual([0, 8, 16, 24, 32, 40].map((i) => expanded.data[i]), [11, 11, 22, 33, 44, 0]);
    const part = partOf(expanded, { x: 2, y: 0, width: 2, height: 1 });
    part.data[0] = 99;
    putPart(expanded, part, { x: 2, y: 0, width: 2, height: 1 });
    assert.equal(expanded.data[8], 99);
    assert.equal(expanded.data[0], 11);
  });

  it('preserves frame duration through undo and duplication', () => {
    const doc = { pixels: makeBuffer(4, 2), history: createHistory(), version: 0 };
    const grid = { columns: 2, rows: 1 };
    setDuration(doc, { grid, column: 0, row: 0 }, 250);
    assert.equal(durationOf(doc, grid, 0, 0), 250);
    assert.equal(stepDoc(doc, 'undo'), true);
    assert.equal(durationOf(doc, grid, 0, 0), null);
    assert.equal(stepDoc(doc, 'redo'), true);
    duplicateTiming(doc, grid, { columns: 3, rows: 1 }, 0, 0);
    assert.equal(durationOf(doc, { columns: 3, rows: 1 }, 1, 0), 250);
  });
});
