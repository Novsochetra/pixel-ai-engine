import assert from 'node:assert/strict';
import { beforeEach, describe, it } from 'node:test';
import { isLive } from '../../src/pixelize/app/static/js/agents/facts.js';
import { undo } from '../../src/pixelize/app/static/js/changes.js';
import { cancelGesture, endGesture, moveGesture, startGesture } from '../../src/pixelize/app/static/js/gestures.js';
import { deselect, selectAll } from '../../src/pixelize/app/static/js/select/actions.js';
import { selectArea } from '../../src/pixelize/app/static/js/select/selection.js';
import { state } from '../../src/pixelize/app/static/js/store.js';
import { docOf, rowsOf } from '../unit/art.js';

const RED = [200, 30, 30, 255];
const MOUSE = { button: 0, pointerType: 'mouse', altKey: false };

describe('a press on the canvas', () => {
  let doc;
  beforeEach(() => {
    doc = docOf(['____', 'bbbb']);
    Object.assign(state, { docs: [doc], activeId: doc.id, tool: 'pencil', mode: 'pixel', colour: RED });
  });

  const start = (x, y) => startGesture(MOUSE, doc, { point: { x, y }, isPan: false });

  it('that begins beside the picture can be undone once the stroke is on it', () => {
    const gesture = start(-3, 0);
    moveGesture(gesture, { x: 0, y: 0 });
    moveGesture(gesture, { x: 2, y: 0 });
    endGesture(gesture);

    assert.deepEqual(rowsOf(doc.pixels), ['rrr_', 'bbbb']);
    undo();
    assert.deepEqual(rowsOf(doc.pixels), ['____', 'bbbb']);
    assert.equal(doc.history.canUndo(), false);
  });

  it('that begins beside the picture draws the whole way in, even in one quick move', () => {
    const gesture = start(-3, 0);
    moveGesture(gesture, { x: 2, y: 0 });
    assert.deepEqual(rowsOf(doc.pixels), ['rrr_', 'bbbb']);
    endGesture(gesture);

    const across = start(-3, 1);
    moveGesture(across, { x: 9, y: 1 });
    endGesture(across);
    assert.deepEqual(rowsOf(doc.pixels), ['rrr_', 'rrrr']);
  });

  it('that a key breaks off keeps what was moved, as one step of undo', () => {
    for (const breakOff of [deselect, selectAll]) {
      doc = docOf(['rb__']);
      Object.assign(state, { docs: [doc], activeId: doc.id, tool: 'select' });
      selectArea(doc, { x: 0, y: 0, width: 1, height: 1 });
      const gesture = start(0, 0);
      moveGesture(gesture, { x: 2, y: 0 });
      breakOff();
      moveGesture(gesture, { x: 3, y: 0 });
      endGesture(gesture);

      assert.deepEqual(rowsOf(doc.pixels), ['_br_']);
      assert.equal(doc.version, 1);
      undo();
      assert.deepEqual(rowsOf(doc.pixels), ['rb__']);
    }
  });

  it('that is taken back leaves a live picture live', () => {
    for (const tool of ['pencil', 'select']) {
      doc.live = { version: doc.version };
      state.tool = tool;
      selectArea(doc, { x: 0, y: 0, width: 1, height: 1 });
      const gesture = start(0, 0);
      moveGesture(gesture, { x: 2, y: 0 });
      cancelGesture(gesture);

      assert.equal(isLive(doc), true);
    }
  });

  it('that only picks a colour changes nothing, so a live picture stays live', () => {
    state.tool = 'picker';
    endGesture(start(1, 1));

    assert.deepEqual(state.colour, [30, 30, 200, 255]);
    assert.equal(doc.version, 0);
  });

  it('that began on one picture never draws on another opened meanwhile', () => {
    const gesture = start(0, 0);
    const other = docOf(['____', '____'], { id: 2 });
    Object.assign(state, { docs: [doc, other], activeId: 2 });
    moveGesture(gesture, { x: 3, y: 0 });

    assert.deepEqual(rowsOf(other.pixels), ['____', '____']);
  });
});
