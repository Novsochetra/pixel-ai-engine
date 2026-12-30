import assert from 'node:assert/strict';
import { describe, it } from 'node:test';
import { remember, touched, undo } from '../../src/pixelize/app/static/js/changes.js';
import { drawSteps } from '../../src/pixelize/app/static/js/claude/steps.js';
import { partOf } from '../../src/pixelize/app/static/js/select/part.js';
import { docOf, drawn, rowsOf } from './art.js';
import { reviewerModule } from './reviewer-page.js';
import { open } from './select-tools.js';

const fix = await reviewerModule('fix');
const hand = await reviewerModule('hand');
const panel = await reviewerModule('fix-panel');
const dot = (x, y) => ({ do: 'pixels', colour: '#1ec81e', points: [[x, y]] });

function drawFix(run, own, steps) {
  const after = drawSteps(own, steps);
  hand.putIn(run, own, after);

  return after;
}

const place = (...area) => ({ area, wrong: 'w', fix: 'f' });

describe('what a fix draws', { skip: !hand }, () => {
  const area = { x: 2, y: 0, width: 2, height: 1 };
  const runOf = (doc) => ({ doc, area, version: null });
  const copyOf = (doc) => partOf(doc.pixels, area);

  it('lands in the reviewed part, and never beside it', () => {
    const doc = open(docOf(['rrrrrr']));
    drawFix(runOf(doc), copyOf(doc), [dot(0, 0), dot(2, 0), dot(-1, 0)]);

    assert.deepEqual(rowsOf(doc.pixels), ['rrgrrr']);
  });

  it('is one undo step, however many draw at the same time', () => {
    const doc = open(docOf(['rrrrrr']));
    const [run, one, other] = [runOf(doc), copyOf(doc), copyOf(doc)];
    drawFix(run, one, [dot(0, 0)]);
    drawFix(run, other, [dot(1, 0)]);
    assert.deepEqual(rowsOf(doc.pixels), ['rrggrr']);

    undo();
    assert.deepEqual(rowsOf(doc.pixels), ['rrrrrr']);
  });

  it('shows each Claude only its own changes', () => {
    const doc = open(docOf(['rrrrrr']));
    const [run, one, other] = [runOf(doc), copyOf(doc), copyOf(doc)];
    drawFix(run, one, [dot(0, 0)]);

    assert.deepEqual(rowsOf(drawFix(run, other, [dot(1, 0)])), ['rg']);
  });

  it('keeps what the person draws in between, as a step of its own', () => {
    const doc = open(docOf(['rrrrrr']));
    const run = runOf(doc);
    const own = drawFix(run, copyOf(doc), [dot(0, 0)]);
    remember(doc);
    doc.pixels = drawn(['brgrrr']);
    touched(doc);
    drawFix(run, own, [dot(1, 0)]);
    assert.deepEqual(rowsOf(doc.pixels), ['brggrr']);

    undo();
    assert.deepEqual(rowsOf(doc.pixels), ['brgrrr']);
  });

  it('is nothing when a step is wrong, or draws what was there', () => {
    const doc = open(docOf(['rrrrrr']));
    assert.throws(() => drawFix(runOf(doc), copyOf(doc), [dot(0, 0), { do: 'smudge' }]), /Step 2/);
    drawFix(runOf(doc), copyOf(doc), [{ ...dot(0, 0), colour: '#c81e1e' }]);

    assert.deepEqual(rowsOf(doc.pixels), ['rrrrrr']);
    assert.equal(doc.history.canUndo(), false);
  });
});

describe('the places to fix', { skip: !fix }, () => {
  const found = { area: { x: 10, y: 20, width: 9, height: 9 }, places: [place(11, 22, 13, 24), place(12, 21, 12, 21)] };

  it('are all of them, counted from the reviewed part', () => {
    const places = fix.placesToFix({ found, chosen: null });

    assert.deepEqual(places.map(({ number, area }) => [number, area]), [[1, [1, 2, 3, 4]], [2, [2, 1, 2, 1]]]);
    assert.equal(panel.fixLabel({ found, chosen: null }), 'Fix all 2');
  });

  it('are only the chosen one, with its own number', () => {
    assert.deepEqual(fix.placesToFix({ found, chosen: 1 }).map(({ number }) => number), [2]);
    assert.equal(panel.fixLabel({ found, chosen: 1 }), 'Fix place 2');
  });
});
