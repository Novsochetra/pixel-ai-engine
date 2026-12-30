import assert from 'node:assert/strict';
import { describe, it } from 'node:test';
import { drawSteps } from '../../src/pixelize/app/static/js/claude/steps.js';
import { colourAt, makeBuffer } from '../../src/pixelize/app/static/js/pixels.js';
import { reviewerModule } from './reviewer-page.js';

const live = await reviewerModule('live');
const RED = '#ff0000';
const row = (y) => ({ do: 'line', colour: RED, from: [0, y], to: [7, y] });
const redsIn = (buffer) => Array.from({ length: 64 }, (_, i) => colourAt(buffer, i % 8, Math.floor(i / 8))).filter(([red]) => red === 255).length;

function start() {
  const own = makeBuffer(8, 8);
  const seen = [];
  const hand = live.startLive(own, { draw: drawSteps, put: (_, after) => seen.push(redsIn(after)) });

  return { own, seen, hand };
}

describe('a drawing that shows while Claude writes it', { skip: !live }, () => {
  it('shows each stroke, and ends as the whole answer says', async () => {
    const { own, seen, hand } = start();
    hand.draw([row(0)]);
    hand.draw([row(1)]);
    await hand.end(drawSteps(own, [row(0)]));

    assert.equal(Math.max(...seen), 16);
    assert.equal(seen.at(-1), 8);
  });

  it('shows nothing more after a wrong step, and takes back what the answer does not keep', async () => {
    const { own, seen, hand } = start();
    hand.draw([row(0)]);
    hand.draw([{ do: 'dance' }]);
    hand.draw([row(2)]);
    await hand.end(own);

    assert.equal(Math.max(...seen), 8);
    assert.equal(seen.at(-1), 0);
  });

  it('puts a half drawing back, and no late stroke comes after', async () => {
    const { seen, hand } = start();
    hand.draw([row(0)]);
    hand.draw([row(1)]);
    await new Promise((resolve) => setTimeout(resolve, 5));
    hand.putBack();
    const count = seen.length;
    await new Promise((resolve) => setTimeout(resolve, 80));

    assert.equal(seen.at(-1), 0);
    assert.equal(seen.length, count);
  });
});
