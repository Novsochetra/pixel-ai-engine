import assert from 'node:assert/strict';
import { beforeEach, describe, it } from 'node:test';
import { redo, undo } from '../../src/pixelize/app/static/js/changes.js';
import { selectionOf } from '../../src/pixelize/app/static/js/select/selection.js';
import { docOf, rowsOf } from './art.js';
import { open } from './select-tools.js';

// The toast is on the page, which Node has not.
globalThis.document = { getElementById: () => ({ replaceChildren() {}, dataset: {} }), createElement: () => ({ append() {}, setAttribute() {}, addEventListener() {} }), createElementNS: () => ({ append() {}, setAttribute() {} }) };
const { cutPart, deselect, flipPart, nudgePart, removePart, selectAll } = await import('../../src/pixelize/app/static/js/select/actions.js');

const TWO = { x: 0, y: 0, width: 2, height: 1 };

describe('what the keys do with a part', () => {
  let doc;
  beforeEach(() => {
    doc = open(docOf(['rbgg']), TWO);
  });

  it('deletes it once, however long the key is held', () => {
    removePart();
    removePart();
    assert.deepEqual(rowsOf(doc.pixels), ['__gg']);
    undo();
    assert.deepEqual(rowsOf(doc.pixels), ['rbgg']);
    assert.equal(doc.history.canUndo(), false);
  });

  it('deletes a moved part, and what it lay on is there again', () => {
    nudgePart(2, 0);
    assert.deepEqual(rowsOf(doc.pixels), ['__rb']);
    removePart();
    assert.deepEqual(rowsOf(doc.pixels), ['__gg']);
  });

  it('flips it, and twice is as it was', () => {
    flipPart('horizontal');
    assert.deepEqual(rowsOf(doc.pixels), ['brgg']);
    flipPart('horizontal');
    assert.deepEqual(rowsOf(doc.pixels), ['rbgg']);
  });

  it('makes one undo step of an arrow held down, but not of the flip after it', () => {
    nudgePart(1, 0);
    nudgePart(1, 0, true);
    flipPart('horizontal');
    nudgePart(-1, 0);
    assert.deepEqual(rowsOf(doc.pixels), ['_brg']);

    undo();
    assert.deepEqual(rowsOf(doc.pixels), ['__br']);
    undo();
    assert.deepEqual(rowsOf(doc.pixels), ['__rb']);
    undo();
    assert.deepEqual(rowsOf(doc.pixels), ['rbgg']);
  });

  it('makes a step of each press of an arrow, and none against the edge', () => {
    nudgePart(1, 0);
    nudgePart(1, 0);
    nudgePart(9, 0);
    undo();
    nudgePart(0, 0);
    assert.equal(redo(), true);
    nudgePart(1, 0);
    assert.equal(redo(), false);
    undo();
    undo();
    undo();
    assert.deepEqual(rowsOf(doc.pixels), ['rbgg']);
    assert.equal(doc.history.canUndo(), false);
  });

  it('starts a new step after an undo, so redo never brings back a wrong picture', () => {
    nudgePart(1, 0);
    undo();
    nudgePart(2, 0);
    assert.equal(redo(), false);
    undo();
    assert.deepEqual(rowsOf(doc.pixels), ['rbgg']);
  });

  it('chooses the whole frame, and nothing without a selection', () => {
    selectAll();
    assert.equal(selectionOf(doc).area.width, 4);
    deselect();
    flipPart('vertical');
    nudgePart(1, 0);
    cutPart();
    assert.equal(doc.history.canUndo(), false);
  });
});
