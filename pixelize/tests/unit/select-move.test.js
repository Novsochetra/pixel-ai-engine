import assert from 'node:assert/strict';
import { beforeEach, describe, it } from 'node:test';
import { redo, remember, touched, undo } from '../../src/pixelize/app/static/js/changes.js';
import { beginSelect, cancelSelect, dragSelect, endSelect } from '../../src/pixelize/app/static/js/select/gesture.js';
import { selectionOf } from '../../src/pixelize/app/static/js/select/selection.js';
import { docOf, drawn, rowsOf, sheetOf } from './art.js';
import { areaOf, at, drag, open } from './select-tools.js';

describe('moving a part', () => {
  let doc;
  beforeEach(() => {
    doc = open(docOf(['r_bbb', '_rbbb']));
    drag(doc, [at(0, 0), at(1, 1)]);
  });

  it('leaves clear pixels behind and shows what lies under its own clear ones', () => {
    drag(doc, [at(0, 0), at(2, 0)]);

    assert.deepEqual(rowsOf(doc.pixels), ['__rbb', '__brb']);
    assert.deepEqual(areaOf(doc), [2, 0, 2, 2]);
  });

  it('never rubs out what it passes over', () => {
    drag(doc, [at(0, 0), at(1, 0), at(2, 0), at(3, 0)]);
    drag(doc, [at(3, 0), at(0, 0)]);

    assert.deepEqual(rowsOf(doc.pixels), ['r_bbb', '_rbbb']);
  });

  it('comes back whole after it hung over the edge', () => {
    drag(doc, [at(0, 0), at(4, 0)]);
    assert.deepEqual(rowsOf(doc.pixels), ['__bbr', '__bbb']);
    drag(doc, [at(4, 0), at(2, 0)]);
    assert.deepEqual(rowsOf(doc.pixels), ['__rbb', '__brb']);

    drag(doc, [at(2, 0), at(99, 99)]);
    assert.deepEqual(areaOf(doc), [4, 1, 2, 2]);
  });

  it('is one step of undo for each drag, with the selection as it was', () => {
    drag(doc, [at(0, 0), at(1, 0), at(2, 0)]);
    drag(doc, [at(2, 0), at(3, 0)]);

    undo();
    assert.deepEqual([rowsOf(doc.pixels), areaOf(doc)], [['__rbb', '__brb'], [2, 0, 2, 2]]);
    undo();
    assert.deepEqual([rowsOf(doc.pixels), areaOf(doc)], [['r_bbb', '_rbbb'], [0, 0, 2, 2]]);
    assert.equal(undo(), false);
    redo();
    redo();
    assert.deepEqual([rowsOf(doc.pixels), areaOf(doc)], [['__brb', '__bbr'], [3, 0, 2, 2]]);
  });

  it('still leaves alone what is under it after an undo', () => {
    drag(doc, [at(0, 0), at(2, 0)]);
    drag(doc, [at(2, 0), at(3, 0)]);
    undo();
    drag(doc, [at(2, 0), at(0, 0)]);

    assert.deepEqual(rowsOf(doc.pixels), ['r_bbb', '_rbbb']);
  });

  it('leaves the first one there when it is a copy, and a copy of the copy too', () => {
    drag(doc, [at(0, 0), at(2, 0)], true);
    assert.deepEqual(rowsOf(doc.pixels), ['r_rbb', '_rbrb']);
    drag(doc, [at(2, 0), at(3, 0)], true);
    assert.deepEqual(rowsOf(doc.pixels), ['r_rrb', '_rbrr']);
  });

  it('is no step of undo when it ends where it began', () => {
    drag(doc, [at(0, 0), at(3, 0), at(0, 0)]);

    assert.equal(doc.history.canUndo(), false);
    assert.deepEqual(rowsOf(doc.pixels), ['r_bbb', '_rbbb']);
    assert.deepEqual(areaOf(doc), [0, 0, 2, 2]);
  });

  it('is taken back when a second finger makes it a pinch', () => {
    const gesture = beginSelect(doc, at(0, 0), false);
    dragSelect(doc, gesture, at(3, 0));
    cancelSelect(doc, gesture);

    assert.deepEqual([rowsOf(doc.pixels), areaOf(doc)], [['r_bbb', '_rbbb'], [0, 0, 2, 2]]);
    assert.equal(doc.history.canUndo(), false);
  });

  it('stops when the picture is changed by an agent in the middle of the drag', () => {
    const gesture = beginSelect(doc, at(0, 0), false);
    dragSelect(doc, gesture, at(1, 0));
    remember(doc);
    doc.pixels = drawn(['ggggg', 'ggggg']);
    touched(doc);
    dragSelect(doc, gesture, at(3, 0));
    endSelect(doc, gesture);

    assert.deepEqual(rowsOf(doc.pixels), ['ggggg', 'ggggg']);
    assert.equal(selectionOf(doc).part, undefined);
  });

  it('takes what was drawn on it since it was put down', () => {
    drag(doc, [at(0, 0), at(2, 0)]);
    remember(doc);
    doc.pixels.data.set([30, 200, 30, 255], 3 * 4);
    touched(doc);
    drag(doc, [at(2, 0), at(0, 0)]);

    assert.deepEqual(rowsOf(doc.pixels), ['rg__b', 'br__b']);
  });

  it('never lands on the frame beside it', () => {
    const sheet = open(sheetOf(['rrrbbb'], 2));
    drag(sheet, [at(1, 0), at(2, 0)]);
    drag(sheet, [at(1, 0), at(2, 0)]);

    assert.deepEqual(rowsOf(sheet.pixels), ['r_rbbb']);
  });
});
