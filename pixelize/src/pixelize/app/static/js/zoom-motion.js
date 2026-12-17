import { activeDoc, changed } from './store.js';
import { viewBetween, wheelStep, zoomAround, zoomIn, zoomOut } from './view.js';

// Short, so a run of wheel notches never lags behind the hand.
const DURATION = 180;
const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
let motion = null;
let wheelCarry = 0;

function frame(now) {
  if (!motion) {
    return;
  }

  const { doc, from, to, start } = motion;
  // Pixelizing again to a new size drops the view; the new picture is fitted, not zoomed.
  if (!doc.view) {
    motion = null;

    return;
  }

  const progress = Math.min(1, (now - start) / DURATION);
  doc.view = viewBetween(from, to, progress);
  if (progress === 1) {
    motion = null;
  } else {
    requestAnimationFrame(frame);
  }

  changed();
}

// Where the view is going: the next notch zooms on from there, not from a frame halfway.
export const viewGoal = (doc) => (motion?.doc === doc ? motion.to : doc.view);

export function moveView(doc, to) {
  if (reducedMotion.matches) {
    motion = null;
    doc.view = to;
    changed();

    return;
  }

  const running = motion !== null;
  motion = { doc, from: doc.view, to, start: performance.now() };
  if (!running) {
    requestAnimationFrame(frame);
  }
}

// A pan or a click in the navigator starts from where the zoom was going.
export function settleView() {
  if (motion) {
    motion.doc.view = motion.to;
    motion = null;
  }
}

export function zoomAt(direction, anchor) {
  const doc = activeDoc();
  if (!doc?.view) {
    return;
  }

  const goal = viewGoal(doc);
  const zoom = direction === 'in' ? zoomIn(goal.zoom) : zoomOut(goal.zoom);
  if (zoom !== goal.zoom) {
    moveView(doc, zoomAround(goal, zoom, anchor.x, anchor.y));
  }
}

export function zoomByWheel(event, anchor) {
  const { zoom, carry } = wheelStep(wheelCarry, event);
  wheelCarry = carry;
  if (zoom) {
    zoomAt(zoom, anchor);
  }
}
