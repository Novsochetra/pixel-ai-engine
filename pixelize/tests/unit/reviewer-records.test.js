import assert from 'node:assert/strict';
import { describe, it } from 'node:test';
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

  it('keeps the tab of its picture, so going to another one never throws the review away', () => {
    const doc = docOf(['rrrr']);
    records.setRecord(doc, { found });

    assert.equal(doc.isUsed, true);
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

  it('forgets what became of the last places when it is reviewed again', () => {
    const doc = docOf(['rrrr']);
    records.setRecord(doc, { found, chosen: 0, outcomes: { 1: 'fixed' }, fixed: { said: 's' } });
    records.setFound(doc, { ...found });
    const { chosen, outcomes, fixed } = records.recordOf(doc);

    assert.deepEqual([chosen, outcomes, fixed], [null, {}, null]);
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
