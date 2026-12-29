import assert from 'node:assert/strict';
import { describe, it } from 'node:test';
import { brushed, brushOf } from '../../src/pixelize/app/static/js/tiles/brushes.js';
import { decorSpot, placedAt } from '../../src/pixelize/app/static/js/tiles/decor-facts.js';
import { blockAt, blocksBetween, boxBetween, openNotes, picturesOf, shownStep, stacked, stateOf, strokesOf } from '../../src/pixelize/app/static/js/tiles/facts.js';

const room = ['......', '......', '......', '......', '######', '######'];
const set = { room, tile: 16, decor: [[0, 0, 10, 12], [12, 0, 20, 6]], placed: [], steps_done: 6, state: 'ready', yes_at: null };

describe('a tile set on the Tiles page', () => {
  it('shows the newest step while it is made, and a picked one once that is done', () => {
    assert.equal(shownStep({ steps_done: 3 }, null), 'pixels');
    assert.equal(shownStep({ steps_done: 3 }, 'room'), 'pixels');
    assert.equal(shownStep({ steps_done: 6 }, 'pieces'), 'pieces');
    assert.equal(shownStep({ steps_done: 0 }, null), 'paintings');
  });

  it('knows the pictures of each step', () => {
    assert.deepEqual(picturesOf({ sources: { wall: 'a', edges: 'b' } }, 'paintings'), ['painting-wall', 'painting-edges']);
    assert.deepEqual(picturesOf({ made: ['kit', 'cover'] }, 'tiles'), ['kit', 'cover']);
    assert.deepEqual(picturesOf({}, 'marks'), ['room']);
  });

  it('says what it waits for', () => {
    assert.deepEqual(stateOf(set), ['waiting', 'Waits for your yes']);
    assert.deepEqual(stateOf({ ...set, yes_at: 5 }), ['done', 'You said yes']);
    assert.deepEqual(stateOf({ ...set, state: 'stuck', problem: 'Too small.' }), ['stuck', 'Too small.']);
    assert.deepEqual(stateOf({ ...set, state: 'making', steps_done: 2 }), ['working', 'Step 2 of 6 is done']);
    assert.equal(openNotes({ notes: [{ is_done: true }, { is_done: false }] }), 1);
  });

  it('puts the pictures of a step under each other', () => {
    const { placed, width, height } = stacked([{ width: 8, height: 4 }, { width: 5, height: 6 }]);

    assert.deepEqual([placed[1].y, width, height], [16, 8, 22]);
  });
});

describe('painting blocks in the room', () => {
  it('finds the block under a pixel, as wide as a tile and half as tall', () => {
    assert.deepEqual(blockAt(set, { x: 17, y: 9 }), { column: 1, row: 1 });
    assert.equal(blockAt(set, { x: 96, y: 9 }), null);
    assert.equal(blockAt(set, { x: 5, y: -1 }), null);
  });

  it('leaves no block out in a quick drag', () => {
    const cells = blocksBetween({ column: 0, row: 0 }, { column: 4, row: 2 });

    assert.deepEqual(cells.map(({ column }) => column), [0, 1, 2, 3, 4]);
    assert.deepEqual(cells.at(-1), { column: 4, row: 2 });
  });

  it('sends blocks that lie in a row as one stroke', () => {
    const cells = [{ column: 2, row: 1 }, { column: 1, row: 1 }, { column: 4, row: 1 }, { column: 1, row: 0 }];

    assert.deepEqual(strokesOf('ground', cells), [
      { block: 'ground', area: [1, 0, 1, 0] },
      { block: 'ground', area: [1, 1, 2, 1] },
      { block: 'ground', area: [4, 1, 4, 1] },
    ]);
  });

  it('lays a whole block of three by three tiles, cut off at the border', () => {
    assert.equal(brushed(brushOf('block'), set, { column: 2, row: 3 }).length, 18);
    assert.equal(brushed(brushOf('block'), set, { column: 0, row: 0 }).length, 6);
    assert.equal(brushOf('bare-block').block, 'bare');
    assert.equal(brushOf('circle'), null);
  });

  it('makes a circle from any corner', () => {
    assert.deepEqual(boxBetween({ x: 9.6, y: 2 }, { x: 3, y: 8.2 }), [3, 2, 10, 8]);
  });
});

describe('decor over the tiles', () => {
  it('stands with its foot on ground that is near', () => {
    assert.deepEqual(decorSpot(set, 1, { x: 30, y: 28 }), { piece: 1, x: 25, y: 22 });
  });

  it('hangs where the pointer is when no ground is near', () => {
    assert.deepEqual(decorSpot(set, 1, { x: 30, y: 8 }), { piece: 1, x: 25, y: 2 });
  });

  it('is taken away from the top', () => {
    const placed = [{ number: 1, piece: 1, x: 0, y: 0 }, { number: 2, piece: 2, x: 4, y: 4 }];

    assert.equal(placedAt({ ...set, placed }, { x: 5, y: 5 }).number, 2);
    assert.equal(placedAt({ ...set, placed }, { x: 1, y: 1 }).number, 1);
    assert.equal(placedAt({ ...set, placed }, { x: 60, y: 60 }), undefined);
  });
});
