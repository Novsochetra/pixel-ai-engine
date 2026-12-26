import assert from 'node:assert/strict';
import { describe, it } from 'node:test';
import { state } from '../../src/pixelize/app/static/js/store.js';
import { docOf, drawn, sheetOf } from './art.js';
import { reviewerModule } from './reviewer-page.js';
import { open } from './select-tools.js';

const records = await reviewerModule('records');
const spots = await reviewerModule('spots');
const found = { keep: 'k', cents: 6, size: '4x1', places: [] };

describe('the review of a picture', { skip: !records }, () => {
  it('stays with its picture', () => {
    const [one, other] = [docOf(['rrrr']), docOf(['bbbb'])];
    records.setRecord(one, { found });

    assert.equal(records.recordOf(one).found, found);
    assert.equal(records.recordOf(other).found, null);
    assert.equal(records.recordOf(null).isBusy, false);
  });

  it('is gone when the picture gets another size, and back when that is undone', () => {
    const doc = docOf(['rrrr']);
    records.setRecord(doc, { found, chosen: 0 });
    const before = doc.pixels;
    doc.pixels = drawn(['rr']);
    assert.equal(records.recordOf(doc).found, null);

    doc.pixels = before;
    assert.equal(records.recordOf(doc).found, found);
  });
});

describe('what is reviewed', { skip: !spots }, () => {
  it('is the picture, or the selected part of it', () => {
    const doc = open(docOf(['rrrr', 'rrrr']));
    assert.deepEqual(spots.reviewedArea(doc), { x: 0, y: 0, width: 4, height: 2 });

    open(doc, { x: 1, y: 0, width: 2, height: 1 });
    assert.deepEqual(spots.reviewedArea(doc), { x: 1, y: 0, width: 2, height: 1 });
  });

  it('never takes pixels of the next frame', () => {
    const doc = open(sheetOf(['rrrrbbbb', 'rrrrbbbb'], 2), { x: 1, y: 0, width: 3, height: 2 });
    doc.selection = { ...doc.selection, area: { x: 3, y: 0, width: 3, height: 2 }, part: drawn(['rrr', 'rrr']), version: doc.version };

    assert.deepEqual(spots.reviewedArea(doc), { x: 3, y: 0, width: 1, height: 2 });
  });
});

describe('going to a place', { skip: !spots }, () => {
  const box = { width: 100, height: 100 };

  it('shows its frame, and leaves the tiles', () => {
    const doc = open(sheetOf(['rrrrbbbb', 'rrrrbbbb'], 2));
    doc.tiled = true;
    state.playing = false;
    spots.viewOfPlace(doc, { area: [5, 0, 6, 1] }, { view: doc.view, box });

    assert.equal(doc.sheet.index, 1);
    assert.equal(doc.tiled, false);
  });

  it('moves the view only when the mark is off the screen', () => {
    const doc = open(docOf(['rrrr', 'rrrr'], { view: { zoom: 10, x: 0, y: 0 } }));
    assert.equal(spots.viewOfPlace(doc, { area: [0, 0, 1, 1] }, { view: doc.view, box }), doc.view);

    doc.view = { zoom: 10, x: -200, y: 0 };
    assert.deepEqual(spots.viewOfPlace(doc, { area: [0, 0, 1, 1] }, { view: doc.view, box }), { zoom: 10, x: 40, y: 40 });
  });
});
