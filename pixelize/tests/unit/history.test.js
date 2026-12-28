import assert from 'node:assert/strict';
import { describe, it } from 'node:test';
import { createHistory } from '../../src/pixelize/app/static/js/history.js';

const picture = (value, width = 1) => ({ width, height: 1, data: new Uint8ClampedArray(width * 4).fill(value) });

describe('history', () => {
  it('undoes and redoes, and a new change ends what could be redone', () => {
    const history = createHistory();
    history.record(picture(1));

    assert.equal(history.undo(picture(2)).data[0], 1);
    assert.equal(history.redo(picture(1)).data[0], 2);
    history.undo(picture(2));
    history.record(picture(1));
    assert.equal(history.canRedo(), false);
    assert.notEqual(history.undo(picture(3)), null);
    assert.equal(history.undo(picture(1)), null);
  });

  it('brings back the size too, as pixelizing again can change it', () => {
    const history = createHistory();
    history.record(picture(5, 3));

    assert.equal(history.undo(picture(6, 1)).width, 3);
  });

  it('keeps 60 steps at most', () => {
    const history = createHistory();
    for (let step = 0; step < 70; step += 1) {
      history.record(picture(step));
    }

    let undone = 0;
    while (history.undo(picture(0))) {
      undone += 1;
    }

    assert.equal(undone, 60);
  });

  it('takes back a step that turned out to be a pinch, leaving nothing to redo', () => {
    const history = createHistory();
    history.record(picture(1));

    assert.equal(history.cancel().data[0], 1);
    assert.equal(history.canUndo(), false);
    assert.equal(history.canRedo(), false);
    assert.equal(history.cancel(), null);
  });

  it('keeps the area of a huge moved part, but not its pixels', () => {
    const history = createHistory();
    const part = { data: new Uint8ClampedArray(5_000_000) };
    history.record(picture(1), { selection: { frame: 'frame', area: 'area', part, under: part } });
    history.record(picture(1), { selection: { frame: 'frame', area: 'area', part: picture(2), under: picture(3) } });

    assert.notEqual(history.undo(picture(1)).selection.part, undefined);
    assert.deepEqual(history.undo(picture(1)).selection, { frame: 'frame', area: 'area' });
  });

  it('keeps fewer steps of a huge sheet, but always the last one', () => {
    const history = createHistory();
    const sheet = { width: 1, height: 1, data: new Uint8ClampedArray(160_000_000) };
    history.record(sheet);
    history.record(sheet);

    assert.notEqual(history.undo(sheet), null);
    assert.equal(history.canUndo(), false);
  });
});
