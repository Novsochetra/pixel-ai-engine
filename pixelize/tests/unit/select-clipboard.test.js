import assert from 'node:assert/strict';
import { beforeEach, describe, it } from 'node:test';
import { framesOf, stepFrame } from '../../src/pixelize/app/static/js/player/sheet.js';
import { state } from '../../src/pixelize/app/static/js/store.js';
import { docOf, rowsOf, sheetOf } from './art.js';
import { open } from './select-tools.js';

// The toast is on the page, which Node has not.
globalThis.document = { getElementById: () => ({ replaceChildren() {}, dataset: {} }), createElement: () => ({ append() {}, setAttribute() {}, addEventListener() {} }), createElementNS: () => ({ append() {}, setAttribute() {} }) };
const { copyPart, cutPart, deselect, nudgePart, pastePart, removePart, selectAll } = await import('../../src/pixelize/app/static/js/select/actions.js');

const TWO = { x: 0, y: 0, width: 2, height: 1 };

describe('cutting, copying and pasting a part', () => {
  let doc;
  beforeEach(() => {
    doc = open(docOf(['rbgg']), TWO);
  });

  it('pastes a copy above the art, where it was, and it can move on', () => {
    copyPart();
    deselect();
    pastePart();
    assert.deepEqual(rowsOf(doc.pixels), ['rbgg']);
    nudgePart(1, 0);
    assert.deepEqual(rowsOf(doc.pixels), ['rrbg']);
  });

  it('cuts once however long the keys are held, so the cut art can still be pasted', () => {
    cutPart();
    cutPart();
    pastePart();
    assert.deepEqual(rowsOf(doc.pixels), ['rbgg']);
  });

  it('pastes back into a last frame it has emptied, not on the one before', () => {
    const sheet = open(sheetOf(['b_r_'], 2));
    stepFrame(sheet, 1);
    selectAll();
    cutPart();
    pastePart();
    assert.deepEqual(rowsOf(sheet.pixels), ['b_r_']);

    removePart();
    stepFrame(sheet, 1);
    assert.equal(framesOf(sheet).length, 1);
  });

  it('stops the frames when an arrow moves it', () => {
    const sheet = open(sheetOf(['r_b_'], 2), { x: 0, y: 0, width: 1, height: 1 });
    state.playing = true;
    nudgePart(1, 0);
    assert.equal(state.playing, false);
    assert.deepEqual(rowsOf(sheet.pixels), ['_rb_']);
  });

  it('cuts from one frame and pastes at the same place in the next', () => {
    const sheet = open(sheetOf(['_rb__g'], 2), { x: 1, y: 0, width: 1, height: 1 });
    cutPart();
    stepFrame(sheet, 1);
    pastePart();

    assert.deepEqual(rowsOf(sheet.pixels), ['__b_rg']);
  });

  it('pastes inside a smaller picture, with another tool chosen', () => {
    open(doc, { x: 2, y: 0, width: 2, height: 1 });
    copyPart();
    const small = open(docOf(['rrr']));
    state.tool = 'pencil';
    pastePart();

    assert.deepEqual(rowsOf(small.pixels), ['rgg']);
    assert.equal(state.tool, 'select');
  });
});
