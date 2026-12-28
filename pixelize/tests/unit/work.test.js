import assert from 'node:assert/strict';
import { afterEach, beforeEach, describe, it, mock } from 'node:test';
import { beforeOf, changesBetween, changesOf, keepBefore, startBefore } from '../../src/pixelize/app/static/js/work/before.js';
import { showBefore, showOriginal, toggleBefore } from '../../src/pixelize/app/static/js/work/compare.js';
import { markAt } from '../../src/pixelize/app/static/js/work/mark.js';
import { endSpot, noteDraw, showSpot } from '../../src/pixelize/app/static/js/work/spot.js';
import { showFrameWith, splitInMiddle, viewAround } from '../../src/pixelize/app/static/js/work/view-around.js';
import { state } from '../../src/pixelize/app/static/js/store.js';
import { docOf, drawn, rowsOf, sheetOf } from './art.js';
import { open } from './select-tools.js';

const change = (doc, rows) => Object.assign(doc, { pixels: drawn(rows), version: doc.version + 1 });

describe('the picture before the work of an agent', () => {
  it('says how many pixels changed, and where', () => {
    const [before, after] = [drawn(['rrrr', 'rrrr', 'rrrr']), drawn(['rrrr', 'rgrb', 'rrrr'])];

    assert.deepEqual(changesBetween(before, after), { count: 2, area: { x: 1, y: 1, width: 3, height: 1 } });
    assert.equal(changesBetween(before, after, { x: 0, y: 0, width: 2, height: 9 }).count, 1);
    assert.deepEqual(changesBetween(before, before), { count: 0, area: null });
  });

  it('stays the first one while the agent draws on, until its work is saved', () => {
    const doc = docOf(['rrr']);
    keepBefore(doc, doc.pixels);
    change(doc, ['grr']);
    keepBefore(doc, doc.pixels);
    assert.equal(changesOf(doc).count, 1);

    doc.before.isOver = true;
    keepBefore(doc, doc.pixels);
    assert.deepEqual(rowsOf(beforeOf(doc).pixels), ['grr']);
  });

  it('is a copy, so a stroke on the picture does not change it', () => {
    const doc = docOf(['rrr']);
    startBefore(doc);
    doc.pixels.data.fill(0);

    assert.deepEqual(rowsOf(beforeOf(doc).pixels), ['rrr']);
  });

  it('is not compared with a picture of another size', () => {
    const doc = docOf(['rrr']);
    startBefore(doc);
    change(doc, ['rrrr']);

    assert.equal(beforeOf(doc), null);
    assert.equal(changesOf(doc).count, 0);
  });
});

describe('before and after', () => {
  afterEach(() => showOriginal('pixel'));

  it('change places with one key, only when there is something to compare', () => {
    const doc = open(docOf(['rrr']));
    toggleBefore();
    assert.deepEqual([state.mode, state.against], ['pixel', 'original']);

    startBefore(doc);
    toggleBefore();
    assert.deepEqual([state.mode, state.against], ['original', 'before']);

    toggleBefore();
    assert.equal(state.mode, 'pixel');
  });

  it('go back to the original when that is chosen', () => {
    showBefore('split');
    showOriginal('split');

    assert.equal(state.against, 'original');
  });
});

describe('where an agent works', () => {
  beforeEach(() => mock.timers.enable({ apis: ['setTimeout'] }));
  afterEach(() => mock.timers.reset());

  it('is what it just drew, under its name', () => {
    const doc = open(docOf(['rrrr']));
    const before = doc.pixels;
    change(doc, ['rrgr']);
    noteDraw(doc, before, 'Temple tiles');

    assert.deepEqual(doc.spot, { who: 'Temple tiles', does: 'drew here', area: { x: 2, y: 0, width: 1, height: 1 } });
    assert.deepEqual(rowsOf(beforeOf(doc).pixels), ['rrrr']);
  });

  it('is forgotten when nothing more comes, but never a newer place', () => {
    const doc = open(docOf(['rrrr']));
    showSpot(doc, { who: 'a', does: 'looks here', area: null });
    mock.timers.tick(200_000);
    const newer = { who: 'a', does: 'drew here', area: null };
    showSpot(doc, newer);
    mock.timers.tick(200_000);
    assert.equal(doc.spot, newer);

    mock.timers.tick(200_000);
    assert.equal(doc.spot, null);
    endSpot(doc);
  });

  it('has a mark round its pixels, and none in another frame', () => {
    const shown = { shown: { x: 4, y: 0, width: 4, height: 4 }, rect: { x: 100, y: 50 }, zoom: 10 };

    assert.deepEqual(markAt({ x: 5, y: 1, width: 2, height: 1 }, shown), { x: 107, y: 57, width: 26, height: 16 });
    assert.equal(markAt({ x: 0, y: 0, width: 2, height: 2 }, shown), null);
    assert.equal(markAt(null, shown), null);
  });
});

describe('going to a place', () => {
  const [shown, box] = [{ x: 0, y: 0, width: 100, height: 50 }, { width: 400, height: 300 }];

  it('brings it to the middle, close enough to see its pixels', () => {
    assert.deepEqual(viewAround({ x: 80, y: 10, width: 20, height: 10 }, { shown, box, least: 2 }), { zoom: 10, x: -700, y: 0 });
  });

  it('never zooms further out than the whole picture', () => {
    assert.equal(viewAround({ x: 0, y: 0, width: 100, height: 50 }, { shown, box, least: 4 }).zoom, 4);
  });

  it('puts the line of Split where it is seen', () => {
    assert.equal(splitInMiddle({ zoom: 10, x: -700 }, { shown, box }), 0.9);
    assert.equal(splitInMiddle({ zoom: 10, x: 300 }, { shown, box }), 0);
  });

  it('shows its frame, and leaves the tiles', () => {
    const doc = open(sheetOf(['rrrrbbbb', 'rrrrbbbb'], 2));
    doc.tiled = true;
    showFrameWith(doc, { x: 5, y: 0 });

    assert.deepEqual([doc.sheet.index, doc.tiled], [1, false]);
  });
});
