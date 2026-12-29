import assert from 'node:assert/strict';
import { describe, it } from 'node:test';
import { hintOf, mainAct, wrongIn } from '../../src/pixelize/app/static/js/tiles/bar-facts.js';
import { onStage, spotIn } from '../../src/pixelize/app/static/js/tiles/places.js';
import { freeBox, startView, viewOf } from '../../src/pixelize/app/static/js/tiles/start-view.js';

const notes = [{ step: 'pieces', is_done: false }, { step: 'pieces', is_done: true }];
const set = { state: 'ready', steps_done: 6, yes_at: null, marks: [{ step: 'pieces' }, { step: 'room' }], notes };

describe('the bar of the Tiles page', () => {
  it('counts what is wrong in each step', () => {
    assert.deepEqual(['paintings', 'pieces', 'room'].map((step) => wrongIn(set, step)), [0, 2, 1]);
  });

  it('has the next step as its one main button, and the yes at the end', () => {
    assert.equal(mainAct(set, 'pieces').title, 'Next: Pixels');
    assert.equal(mainAct(set, 'tiles').step, 'room');
    assert.equal(mainAct(set, null).act, 'yes');
    assert.equal(mainAct({ ...set, yes_at: 5 }, null).act, 'export');
    assert.equal(mainAct({ ...set, state: 'stuck' }, 'pieces').act, 'about');
  });

  it('waits while a step is made', () => {
    assert.equal(mainAct({ ...set, state: 'making', steps_done: 2 }, 'pieces').act, '');
    assert.equal(mainAct({ ...set, state: 'making' }, 'room').act, '');
  });

  it('says what to look for in a step, and how a tool works', () => {
    assert.match(hintOf(set, { step: 'pieces', tool: 'move' }), /stone whole/);
    assert.match(hintOf(set, { step: 'pieces', tool: 'circle' }), /Drag round/);
    assert.equal(hintOf(set, { step: 'room', tool: 'move' }), '');
  });
});

describe('a spot on a step', () => {
  const placed = [
    { name: 'kit', x: 0, y: 0, image: { width: 50, height: 40 } },
    { name: 'mat', x: 0, y: 52, image: { width: 90, height: 30 } },
  ];

  it('is kept in the pixels of its own picture, and shows there again', () => {
    const spot = spotIn(placed, [10, 60, 30, 90]);

    assert.deepEqual(spot, { picture: 'mat', box: [10, 8, 30, 30] });
    assert.deepEqual(onStage(placed, spot), [10, 60, 30, 82]);
  });

  it('is nowhere between the pictures, or when its picture does not show', () => {
    assert.equal(spotIn(placed, [10, 42, 20, 50]), null);
    assert.equal(onStage(placed, { picture: 'room', box: [0, 0, 1, 1] }), null);
  });

  it('comes to the middle of what the open side leaves free', () => {
    const free = freeBox({ width: 1000, height: 600 }, { offsetWidth: 300, offsetHeight: 600 });

    assert.deepEqual(free, { width: 700, height: 600 });
    assert.deepEqual(viewOf([10, 10, 20, 20], 2, free), { zoom: 4, x: 290, y: 240 });
    assert.deepEqual(freeBox({ width: 375, height: 600 }, { offsetWidth: 375, offsetHeight: 200 }), { width: 375, height: 400 });
  });

  it('begins large enough to judge a pixel piece', () => {
    assert.equal(startView({ kind: 'pixels', width: 900, height: 900 }, { width: 400, height: 400 }).zoom, 2);
  });
});
