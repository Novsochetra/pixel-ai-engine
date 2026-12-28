import assert from 'node:assert/strict';
import { test } from 'node:test';
import { boxBetween, notePlace } from '../../src/scene_checker/page/static/js/circle.js';

test('a drag to any side gives the same box, in whole pixels', () => {
  const box = { x: 10, y: 20, width: 31, height: 21 };

  assert.deepEqual(boxBetween({ x: 10.4, y: 20.2 }, { x: 40.1, y: 40.9 }, 3), box);
  assert.deepEqual(boxBetween({ x: 40.1, y: 40.9 }, { x: 10.4, y: 20.2 }, 3), box);
});

test('a tap puts a small circle round the spot', () => {
  assert.deepEqual(boxBetween({ x: 50, y: 50 }, { x: 50.5, y: 50 }, 3), { x: 38, y: 38, width: 24, height: 24 });
});

test('the note never leaves the stage', () => {
  const stage = { width: 400, height: 300 };
  const note = { width: 280, height: 120 };

  assert.deepEqual(notePlace({ x: 20, y: 20, width: 40, height: 40 }, note, stage), { x: 20, y: 68 });
  assert.deepEqual(notePlace({ x: 380, y: 250, width: 40, height: 40 }, note, stage), { x: 112, y: 122 });
  assert.deepEqual(notePlace({ x: -50, y: 0, width: 500, height: 300 }, note, stage), { x: 8, y: 8 });
});
