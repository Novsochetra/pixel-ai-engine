import assert from 'node:assert/strict';
import { test } from 'node:test';
import { closeTo, fitted, moved, nextLevel, toStage, toWorld, zoomedAt } from '../../src/scene_checker/page/static/js/view.js';

const stage = { width: 960, height: 700 };

test('a zone is shown whole, at a whole zoom when there is room', () => {
  assert.equal(fitted({ x: 0, y: 0, width: 384, height: 216 }, stage).zoom, 2);
  assert.ok(fitted({ x: 0, y: 0, width: 4000, height: 216 }, stage).zoom < 1);
});

test('a mark is shown at 3x, in the middle', () => {
  const mark = { x: 100, y: 50, width: 20, height: 10 };
  const place = toStage(closeTo(mark, stage), mark);

  assert.equal(place.width, 60);
  assert.equal(place.x + place.width / 2, stage.width / 2);
});

test('a mark too large for 3x is shown whole', () => {
  assert.equal(closeTo({ x: 0, y: 0, width: 384, height: 216 }, stage).zoom, 2);
});

test('zoom keeps the point under the pointer in its place', () => {
  const view = { left: 10, top: 20, zoom: 2 };
  const point = { x: 300, y: 200 };

  assert.deepEqual(toWorld(zoomedAt(view, point, 4), point), toWorld(view, point));
});

test('zoom goes from level to level and stops at the ends', () => {
  assert.equal(nextLevel(0.4, true), 1);
  assert.equal(nextLevel(3, false), 2);
  assert.equal(nextLevel(8, true), 8);
  assert.equal(nextLevel(0.4, false), 0.4);
});

test('a drag moves the world with the pointer', () => {
  assert.deepEqual(moved({ left: 10, top: 10, zoom: 2 }, 20, -20), { left: 0, top: 20, zoom: 2 });
});
