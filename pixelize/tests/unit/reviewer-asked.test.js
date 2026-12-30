import assert from 'node:assert/strict';
import { describe, it } from 'node:test';
import { colourAt, makeBuffer } from '../../src/pixelize/app/static/js/pixels.js';
import { reviewerModule } from './reviewer-page.js';

const asked = await reviewerModule('asked');
const within = await reviewerModule('within');
const FRAME = { x: 0, y: 0, width: 200, height: 100 };
const PART = { x: 50, y: 40, width: 10, height: 6 };
const given = (more) => ({ part: PART, words: ' a torn edge ', frame: FRAME, size: '400x100', ...more });

describe('a part the user marks for Claude', { skip: !asked }, () => {
  it('needs no review, and shows Claude a little around it', () => {
    const { index, found } = asked.withAsked(null, given());

    assert.equal(index, 0);
    assert.deepEqual(found.places, [{ area: [50, 40, 59, 45], wrong: 'a torn edge', fix: '', asked: true }]);
    assert.deepEqual(found.area, { x: 26, y: 16, width: 58, height: 54 });
  });

  it('comes after the places of a review, and the same part keeps its number', () => {
    const review = { keep: 'the face', by: 'Claude', cents: 9, area: FRAME, places: [{ area: [1, 1, 4, 4], wrong: 'flat', fix: 'shade' }] };
    const first = asked.withAsked(review, given());
    const again = asked.withAsked(first.found, given({ words: '' }));

    assert.deepEqual([first.index, first.found.places.length, first.found.keep, first.found.by], [1, 2, 'the face', 'Claude']);
    assert.deepEqual([again.index, again.found.places.length, again.found.places[1].wrong], [1, 2, '']);
    assert.equal(asked.wordsOf(again.found.places[1]), 'Something looks off here');
  });

  it('never sends the art of two frames together', () => {
    const { found } = asked.withAsked(null, given());
    const frame = { ...FRAME, x: 200 };
    const next = asked.withAsked(found, given({ frame, part: { ...PART, x: 201 } }));

    assert.equal(next.found.places.length, 1);
    assert.equal(next.found.area.x, 200);
  });

  it('is all that can change, unless a place of a review is mended with it', () => {
    const steps = [{ do: 'fill', colour: '#ff0000', at: [0, 0] }];
    const redAt = (areas, x, y) => colourAt(within.drawIn(makeBuffer(8, 8), steps, areas), x, y)[0] === 255;
    const own = { area: [2, 2, 4, 4], asked: true };

    assert.deepEqual([redAt(within.areasOf([own]), 2, 2), redAt(within.areasOf([own]), 4, 4), redAt(within.areasOf([own]), 5, 4)], [true, true, false]);
    assert.equal(redAt(within.areasOf([own, { area: [0, 0, 1, 1] }]), 7, 7), true);
  });
});
