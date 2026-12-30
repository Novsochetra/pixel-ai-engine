import assert from 'node:assert/strict';
import { describe, it } from 'node:test';
import { drawSteps } from '../../src/pixelize/app/static/js/claude/steps.js';
import { colourAt, makeBuffer } from '../../src/pixelize/app/static/js/pixels.js';
import { between, reveal } from '../../src/pixelize/app/static/js/work/reveal.js';
import { fakePage } from './fake-page.js';

const redsIn = (buffer) => Array.from({ length: 64 }, (_, i) => colourAt(buffer, i % 8, Math.floor(i / 8))).filter(([red]) => red === 255).length;
const before = makeBuffer(8, 8);
const after = drawSteps(before, [{ do: 'line', colour: '#ff0000', from: [0, 0], to: [7, 0] }]);

describe('a change that is drawn in', () => {
  it('goes from one picture to the next a few pixels at a time', () => {
    assert.deepEqual([...between(before, after, { isAtOnce: false })].map(redsIn), [3, 6, 8]);
    assert.deepEqual([...between(before, after, { isAtOnce: true })].map(redsIn), [8]);
    assert.deepEqual([...between(before, before, { isAtOnce: false })], []);
  });

  it('leaves the picture whole, and stops when someone draws on', async () => {
    fakePage();
    const doc = { pixels: after, version: 4, layer: null };
    const shown = reveal(doc, before);
    assert.ok(doc.layer);
    assert.equal(doc.pixels, after);

    Object.assign(doc, { version: 5, layer: null });
    await shown;
    assert.equal(doc.layer, null);
  });
});
