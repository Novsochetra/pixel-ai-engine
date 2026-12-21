import { activeDoc, changed } from './store.js';
import { followShare, isNotch, onWholePixels, settleZoom, viewBetween, wheelZoom, zoomAround, zoomIn, zoomOut } from './view.js';

// Longer than the gap between two wheel events of one swipe, short enough to feel like its end.
const WHEEL_REST = 140;
const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
let motion = null;

// A wheel zoom goes through any zoom on its way, but rests on a whole one so the art is sharp.
function restingGoal({ goal, wheel }) {
  if (!wheel) {
    return goal;
  }

  return onWholePixels(zoomAround(goal, settleZoom(wheel.from, goal.zoom), wheel.anchor.x, wheel.anchor.y));
}

function aim(doc, goal, wheel) {
  if (motion && motion.doc !== doc) {
    settleView();
  }

  motion = { doc, goal, wheel, last: motion?.last ?? performance.now() };
  changed();
}

// Runs at the start of each paint, so the paint shows the view of its own frame.
export function stepZoom(now) {
  // Pixelizing again to a new size drops the view; the new picture is fitted, not zoomed.
  if (!motion?.doc.view) {
    motion = null;

    return;
  }

  if (motion.wheel && now - motion.wheel.at > WHEEL_REST) {
    motion.goal = restingGoal(motion);
    motion.wheel = null;
  }

  const { doc, goal, last } = motion;
  doc.view = viewBetween(doc.view, goal, reducedMotion.matches ? 1 : followShare(now - last));
  motion.last = Math.max(last, now);
  if (doc.view === goal && !motion.wheel) {
    motion = null;
  }

  // Asks for the next paint while the zoom runs, and shows where it ended.
  changed();
}

// Two fingers that only drag still drift apart a little, which must not count as a zoom.
const PINCH_LEAST = 0.15;

export function settlePinch(doc, { from, anchor }) {
  const zoom = settleZoom(from, doc.view.zoom, PINCH_LEAST);
  moveView(doc, onWholePixels(zoomAround(doc.view, zoom, anchor.x, anchor.y)));
}

// Where the view is going: the next notch zooms on from there, not from a frame halfway.
export const viewGoal = (doc) => (motion?.doc === doc ? motion.goal : doc.view);

export const moveView = (doc, goal) => aim(doc, goal, null);

// A pan or a click in the navigator starts from where the zoom was going.
export function settleView() {
  if (motion?.doc.view) {
    motion.doc.view = restingGoal(motion);
  }

  motion = null;
}

export function zoomAt(direction, anchor) {
  const doc = activeDoc();
  if (!doc?.view) {
    return;
  }

  const goal = motion?.doc === doc ? restingGoal(motion) : doc.view;
  const zoom = direction === 'in' ? zoomIn(goal.zoom) : zoomOut(goal.zoom);
  if (zoom !== goal.zoom) {
    moveView(doc, onWholePixels(zoomAround(goal, zoom, anchor.x, anchor.y)));
  }
}

export function zoomByWheel(event, anchor) {
  const doc = activeDoc();
  const wheel = motion?.doc === doc ? motion.wheel : null;
  // A swipe builds up from small events, so a big first one is a mouse: go straight to the next step.
  if (!wheel && isNotch(event)) {
    zoomAt(event.deltaY < 0 ? 'in' : 'out', anchor);

    return;
  }

  const goal = viewGoal(doc);
  const zoom = wheelZoom(goal.zoom, event);
  aim(doc, zoomAround(goal, zoom, anchor.x, anchor.y), { from: wheel?.from ?? goal.zoom, anchor, at: performance.now() });
}
