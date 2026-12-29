import assert from 'node:assert/strict';
import { test } from 'node:test';
import { reviewerModule } from './reviewer-page.js';

const part = await reviewerModule('scene-part');
const options = { skip: !part };
const CANVAS = { left: 0, top: 0, right: 4000, bottom: 216 };

test('a review is about the part of the canvas in view', options, () => {
  const area = part.partToReview({ left: -20.4, top: -300, right: 700.2, bottom: 500 }, CANVAS);

  assert.deepEqual(area, { left: 0, top: 0, right: 701, bottom: 216 });
  assert.equal(part.listOf(area), '0,0,701,216');
});

test('a part too wide for Claude is never paid for', options, () => {
  assert.throws(() => part.partToReview({ left: 0, top: 0, right: 3000, bottom: 216 }, CANVAS), /Zoom in/);
});

test('what it found lies where it is in the scene', options, () => {
  const places = [{ area: [1, 2, 3, 4], wrong: 'It floats.', fix: 'Move it 3 down.' }];

  assert.deepEqual(part.notesOf(places, { left: 100, top: 10 }), [{ words: 'It floats.', fix: 'Move it 3 down.', box: [101, 12, 103, 14] }]);
  assert.equal(part.countOf(places), 'Reviewed: 1 note to fix.');
});
