import assert from 'node:assert/strict';
import { beforeEach, describe, it } from 'node:test';
import { state } from '../../src/pixelize/app/static/js/store.js';
import { docOf } from '../unit/art.js';
import { fakePage } from '../unit/fake-page.js';

fakePage();
globalThis.matchMedia = () => ({ matches: false });
const heard = {};
const canvas = {
  addEventListener: (name, listener) => (heard[name] = listener),
  getBoundingClientRect: () => ({ left: 0, top: 0 }),
  setPointerCapture: () => {},
  getContext: () => ({}),
};
const stage = { dataset: {} };
const { getElementById } = document;
document.getElementById = (id) => ({ canvas, stage })[id] ?? getElementById(id);

const { listenToPointer, setSpace } = await import('../../src/pixelize/app/static/js/pointer.js');
listenToPointer();

const mouse = (name, x, more = {}) => heard[name]({ pointerId: 1, pointerType: 'mouse', button: 0, altKey: false, clientX: x, clientY: 20, ...more });

function drag(from, to, more) {
  mouse('pointerdown', from, more);
  mouse('pointermove', to, more);
  mouse('pointerup', to, more);
}

describe('the line between before and after', () => {
  let doc;
  beforeEach(() => {
    doc = docOf(['________', '________'], { view: { zoom: 20, x: 0, y: 0 } });
    Object.assign(state, { docs: [doc], activeId: doc.id, tool: 'hand', mode: 'split', split: 0.5 });
    setSpace(false);
  });

  it('follows a drag with every tool, the hand too', () => {
    for (const tool of ['pencil', 'select', 'hand']) {
      Object.assign(state, { tool, split: 0.5 });
      drag(80, 120);

      assert.equal(state.split, 0.75, tool);
      assert.equal(doc.view.x, 0, tool);
    }
  });

  it('leaves the rest of the picture to the hand', () => {
    drag(20, 50);

    assert.equal(state.split, 0.5);
    assert.equal(doc.view.x, 30);
  });

  it('stays while Space or the middle button moves the view', () => {
    drag(80, 120, { button: 1 });
    assert.equal(state.split, 0.5);
    assert.equal(doc.view.x, 40);

    setSpace(true);
    drag(120, 160);
    assert.equal(state.split, 0.5);
    assert.equal(doc.view.x, 80);
  });

  it('shows under the pointer that it can be dragged', () => {
    mouse('pointermove', 80);
    assert.equal(stage.dataset.grip, 'split');

    mouse('pointermove', 20);
    assert.equal(stage.dataset.grip, '');
  });
});
