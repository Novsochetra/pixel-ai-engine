import assert from 'node:assert/strict';
import { describe, it } from 'node:test';
import { redo, undo } from '../../src/pixelize/app/static/js/changes.js';
import { colourAt, makeBuffer, paint } from '../../src/pixelize/app/static/js/pixels.js';
import { addFrame } from '../../src/pixelize/app/static/js/player/add-frame.js';
import { closeSheet, foundGrid, frameIndex, framesOf, openSheet, shownRect, stepFrame } from '../../src/pixelize/app/static/js/player/sheet.js';
import { docOf, rowsOf, sheetOf } from './art.js';
import { open } from './select-tools.js';

const gridOf = (doc) => [doc.sheet.grid.columns, doc.sheet.grid.rows];

describe('adding a frame', () => {
  it('puts a copy of a single figure beside it, and shows the copy', () => {
    const doc = sheetOf(['rb', 'g_'], 1);

    assert.equal(addFrame(doc), true);
    assert.deepEqual(rowsOf(doc.pixels), ['rbrb', 'g_g_']);
    assert.deepEqual([framesOf(doc).length, frameIndex(doc)], [2, 1]);
    assert.deepEqual(shownRect(doc), { x: 2, y: 0, width: 2, height: 2 });
  });

  it('puts it right after the frame that shows, and moves the later ones on', () => {
    const doc = sheetOf(['rrbbgg'], 3);
    stepFrame(doc, 1);
    addFrame(doc);

    assert.deepEqual(rowsOf(doc.pixels), ['rrbbbbgg']);
    assert.equal(frameIndex(doc), 2);
  });

  it('uses the room a shorter row has, and leaves the other rows alone', () => {
    const doc = sheetOf(['rrbbgg', 'rrbb__'], 3);
    doc.sheet = { ...doc.sheet, grid: { columns: 3, rows: 2 }, row: 1 };
    addFrame(doc);

    assert.deepEqual(rowsOf(doc.pixels), ['rrbbgg', 'rrrrbb']);
    assert.deepEqual(gridOf(doc), [3, 2]);
  });

  it('finds the row of the frame that shows when all rows do', () => {
    const doc = sheetOf(['rrbb', 'gg__'], 2);
    doc.sheet = { ...doc.sheet, grid: { columns: 2, rows: 2 }, row: 'all', index: 2 };
    addFrame(doc);

    assert.deepEqual(rowsOf(doc.pixels), ['rrbb', 'gggg']);
    assert.equal(frameIndex(doc), 3);
  });

  it('fills the new room of the other rows with the background', () => {
    const doc = sheetOf(['grgb', 'gbgr'], 2);
    doc.sheet = { ...doc.sheet, grid: { columns: 2, rows: 2 } };
    addFrame(doc);

    assert.deepEqual(rowsOf(doc.pixels), ['grgrgb', 'gbgrgg']);
  });

  it('loses no pixel of a sheet that does not divide evenly', () => {
    const doc = sheetOf(['rrrbb', 'rr_bb'], 2);
    addFrame(doc);

    assert.deepEqual(rowsOf(doc.pixels), ['rrrrrrbb_', 'rr_rr_bb_']);
    assert.deepEqual(gridOf(doc), [3, 1]);
  });

  it('shows the copy of an empty frame too', () => {
    const doc = sheetOf(['__'], 1);
    addFrame(doc);

    assert.deepEqual([framesOf(doc).length, frameIndex(doc)], [2, 1]);
  });

  it('stops where a browser can draw no wider sheet, and changes nothing', () => {
    const pixels = makeBuffer(10_000, 1);
    paint(pixels, 0, 0, [200, 30, 30, 255]);
    const doc = { ...sheetOf(['r'], 1), pixels };

    assert.equal(addFrame(doc), false);
    assert.equal(doc.pixels, pixels);
    assert.equal(doc.history.canUndo(), false);
  });

  it('keeps the zoom', () => {
    const doc = sheetOf(['rb'], 1);
    const { view } = doc;
    addFrame(doc);

    assert.equal(doc.view, view);
  });
});

describe('an added frame', () => {
  it('is drawn on by itself, and comes and goes with undo and redo', () => {
    const doc = open(sheetOf(['rb'], 1));
    const { view } = doc;
    addFrame(doc);
    undo();
    assert.deepEqual([rowsOf(doc.pixels), gridOf(doc), frameIndex(doc)], [['rb'], [1, 1], 0]);
    assert.equal(doc.view, view);

    redo();
    assert.deepEqual([rowsOf(doc.pixels), gridOf(doc), frameIndex(doc)], [['rbrb'], [2, 1], 1]);
  });

  it('is found again after the frames were closed and opened', () => {
    const doc = sheetOf(['rrr'], 1);
    addFrame(doc);
    assert.notDeepEqual(foundGrid(doc), { columns: 2, rows: 1 });
    closeSheet(doc);
    openSheet(doc);

    assert.deepEqual(gridOf(doc), [2, 1]);
  });

  it('does not cut a picture taken back to one frame while the frames were closed', () => {
    const doc = open(sheetOf(['rg', 'rg', 'rg'], 1));
    addFrame(doc);
    closeSheet(doc);
    undo();
    openSheet(doc);

    assert.deepEqual(gridOf(doc), [1, 1]);
  });
});

describe('undo of a stroke', () => {
  it('keeps a cut that was typed after it', () => {
    const doc = open(docOf(['rbgr']));
    openSheet(doc, { columns: 1, rows: 1 });
    doc.history.record(doc.pixels, { place: { grid: { columns: 1, rows: 1 }, row: 0, index: 0 } });
    openSheet(doc, { columns: 2, rows: 1 });
    undo();

    assert.deepEqual(gridOf(doc), [2, 1]);
    assert.equal(colourAt(doc.pixels, 0, 0)[0], 200);
  });
});
