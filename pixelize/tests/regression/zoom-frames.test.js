import assert from 'node:assert/strict';
import { beforeEach, describe, it } from 'node:test';

// A browser's frames: a callback cancelled earlier in the same frame does not run.
let waiting = new Map();
let nextId = 1;
let now = 0;
globalThis.requestAnimationFrame = (callback) => {
  waiting.set(nextId, callback);

  return nextId++;
};
globalThis.cancelAnimationFrame = (id) => waiting.delete(id);
globalThis.matchMedia = () => ({ matches: false });
performance.now = () => now;

function runFrame() {
  now += 16;
  const ids = [...waiting.keys()];
  for (const id of ids) {
    const callback = waiting.get(id);
    waiting.delete(id);
    callback?.(now);
  }
}

const js = '../../src/pixelize/app/static/js';
const { oncePerFrame } = await import(`${js}/frames.js`);
const { onChange, state } = await import(`${js}/store.js`);
const { settlePinch, settleView, stepZoom, viewGoal, zoomAt, zoomByWheel } = await import(`${js}/zoom-motion.js`);

const anchor = { x: 100, y: 80 };
const doc = { id: 1, view: null };
let painted = [];
onChange(oncePerFrame((time) => {
  stepZoom(time);
  painted.push(doc.view.zoom);
}));

const runFrames = (count) => Array.from({ length: count }, runFrame);
const swipe = (deltaY) => zoomByWheel({ deltaY, deltaMode: 0 }, anchor);

describe('zoom frames', () => {
  beforeEach(() => {
    settleView();
    runFrames(2);
    doc.view = { zoom: 2, x: 0, y: 0 };
    state.docs = [doc];
    state.activeId = doc.id;
    painted = [];
  });

  // Each step of the zoom used to cancel the paint before it, so only the end was ever shown.
  it('paints every frame of a zoom, not only its end', () => {
    zoomAt('in', anchor);
    runFrames(5);

    assert.equal(painted.length, 5);
    assert.equal(new Set(painted).size, 5);
    assert.ok(painted.every((zoom) => zoom > 2 && zoom < 3));

    runFrames(60);
    assert.equal(painted.at(-1), 3);
    assert.equal(waiting.size, 0);
  });

  it('grows with a swipe in small steps and rests on a whole zoom', () => {
    for (let i = 0; i < 25; i += 1) {
      swipe(-12);
      runFrame();
    }

    const jumps = painted.slice(1).map((zoom, i) => zoom / painted[i]);
    assert.ok(Math.max(...jumps) < 1.1);

    runFrames(80);
    assert.equal(doc.view.zoom, 6);
    assert.ok(Number.isInteger(doc.view.x) && Number.isInteger(doc.view.y));
    assert.equal(waiting.size, 0);
  });

  it('takes a mouse notch straight to the next step', () => {
    swipe(-100);

    assert.equal(viewGoal(doc).zoom, 3);
  });

  it('rests on a whole zoom when a click cuts a swipe short', () => {
    swipe(-30);
    runFrame();
    settleView();

    assert.equal(doc.view.zoom, 3);
  });

  it('eases a lifted pinch onto a whole zoom, and a two-finger drag back onto its own', () => {
    doc.view = { zoom: 2.7, x: 0.4, y: 0 };
    settlePinch(doc, { from: 2, anchor });
    runFrame();
    assert.ok(doc.view.zoom > 2.7 && doc.view.zoom < 3);
    runFrames(60);
    assert.equal(doc.view.zoom, 3);

    doc.view = { zoom: 3.1, x: 0.4, y: 0 };
    settlePinch(doc, { from: 3, anchor });
    runFrames(60);
    assert.equal(doc.view.zoom, 3);
    assert.ok(Number.isInteger(doc.view.x));
  });

  it('stops when the picture is replaced in the middle of a zoom', () => {
    zoomAt('in', anchor);
    doc.view = null;
    stepZoom(now);

    assert.equal(doc.view, null);
  });
});
