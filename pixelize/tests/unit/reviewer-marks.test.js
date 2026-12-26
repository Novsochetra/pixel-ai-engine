import assert from 'node:assert/strict';
import { describe, it } from 'node:test';
import { reviewerModule } from './reviewer-page.js';

const marks = await reviewerModule('marks');
const place = (...area) => ({ area, wrong: 'w', fix: 'f' });

describe('the marks of a review', { skip: !marks }, () => {
  const view = { shown: { x: 16, y: 0, width: 16, height: 16 }, rect: { x: 100, y: 50 }, zoom: 4 };

  it('lie on the pixels they name, both ends included', () => {
    assert.deepEqual(marks.marksOn([place(18, 2, 19, 5)], view), [{ index: 0, x: 108, y: 58, width: 8, height: 16 }]);
  });

  it('show only in their own frame, and keep their numbers', () => {
    const shown = marks.marksOn([place(0, 0, 3, 3), place(14, 0, 17, 0)], view);

    assert.deepEqual(shown, [{ index: 1, x: 100, y: 50, width: 8, height: 4 }]);
  });

  it('move from the reviewed part to the whole picture', () => {
    assert.deepEqual(marks.movedPlaces([place(1, 2, 3, 4)], { x: 10, y: 20 })[0].area, [11, 22, 13, 24]);
  });
});
