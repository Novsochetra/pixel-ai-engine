import assert from 'node:assert/strict';
import { describe, it } from 'node:test';
import { stepFrame } from '../../src/pixelize/app/static/js/player/sheet.js';
import { selectArea, selectionOf, shownSelection } from '../../src/pixelize/app/static/js/select/selection.js';
import { state } from '../../src/pixelize/app/static/js/store.js';
import { docOf, sheetOf } from './art.js';
import { areaOf, at, drag, open } from './select-tools.js';

describe('choosing a part', () => {
  it('takes what lies between the two ends, in any direction, kept to the picture', () => {
    const doc = open(docOf(['rrrr', 'rrrr', 'rrrr']));

    drag(doc, [at(2, 2), at(1, 1)]);
    assert.deepEqual(areaOf(doc), [1, 1, 2, 2]);
    drag(doc, [at(-9, -9), at(0, 1)]);
    assert.deepEqual(areaOf(doc), [0, 0, 1, 2]);
    assert.equal(doc.history.canUndo(), false);
  });

  it('is let go by a click beside it, or by a drag that never meets the picture', () => {
    const doc = open(docOf(['rrrr']));
    drag(doc, [at(0, 0), at(1, 0)]);
    drag(doc, [at(3, 0), at(3, 0)]);
    assert.equal(selectionOf(doc), null);

    drag(doc, [at(0, 5), at(3, 9)]);
    assert.equal(selectionOf(doc), null);
  });

  it('shows only with the Select tool, on the frame it was made in', () => {
    const doc = open(sheetOf(['rrbb'], 2));
    selectArea(doc, { x: 0, y: 0, width: 1, height: 1 });
    state.tool = 'pencil';
    assert.equal(shownSelection(), null);

    state.tool = 'select';
    assert.deepEqual(areaOf(doc), [0, 0, 1, 1]);
    stepFrame(doc, 1);
    assert.equal(shownSelection(), null);
    stepFrame(doc, 1);
    assert.equal(shownSelection(), null);
  });
});
