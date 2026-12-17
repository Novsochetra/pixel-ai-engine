import { activeDoc } from './store.js';
import { pinchView } from './view.js';
import { zoomByWheel } from './zoom-motion.js';

const touches = new Map();
let pinch = null;

// The second finger down turns the touch into a pinch, from the view as it was then.
export function touchDown(event, point, view) {
  if (event.pointerType !== 'touch') {
    return false;
  }

  touches.set(event.pointerId, point);
  if (touches.size !== 2) {
    return false;
  }

  pinch = { view, from: [...touches.values()] };

  return true;
}

export function touchMove(event, point) {
  if (!touches.has(event.pointerId)) {
    return null;
  }

  touches.set(event.pointerId, point);

  return pinch ? pinchView(pinch.view, pinch.from, [...touches.values()]) : null;
}

export function touchUp(event) {
  touches.delete(event.pointerId);
  pinch = null;
}

export function listenToWheel(canvas, local) {
  canvas.addEventListener('wheel', (event) => {
    const doc = activeDoc();
    if (!doc?.view) {
      return;
    }

    event.preventDefault();
    zoomByWheel(event, local(event));
  }, { passive: false });
}
