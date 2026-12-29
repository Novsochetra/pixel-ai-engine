import { byId, pointOn } from '../dom.js';
import { pinchView } from '../view.js';
import { scenePoint, wheel } from './camera.js';
import { openPicked } from './editing.js';
import { boxBetween, isChosen, layerAt } from './facts.js';
import { ENDS } from './gesture-ends.js';
import { isDrawnAt } from './images.js';
import { shown } from './marks.js';
import { model, scenesChanged, select } from './model.js';
import { pressSign, pullSign } from './sign-pulls.js';
import { signAt } from './tags.js';

// What a press on the stage becomes until it is let go: a move of the view, of the chosen layers, of a sign, or a box.

const STILL = 4;
const fingers = new Map();
let gesture = null;
let isSpace = false;

export const setSpace = (isDown) => {
  isSpace = isDown;
  byId('scenes-canvas').dataset.hand = String(isDown);
};

const isPan = (event) => event.button === 1 || isSpace || model.tool === 'hand';

function pressLayer(event, layer) {
  const isMore = event.shiftKey || event.metaKey || event.ctrlKey;
  const wasChosen = isChosen(model.selected, layer);
  if (isMore) {
    const next = new Set(model.selected);
    next[wasChosen ? 'delete' : 'add'](layer.id);
    select(next);
  } else if (!wasChosen) {
    select([layer.id]);
  }

  return { kind: 'move', layer, wasChosen: wasChosen && !isMore, isCopy: event.altKey };
}

// A finger on nothing moves the view, as there is no wheel; a mouse there pulls a box.
function startOf(event, point) {
  if (isPan(event)) {
    return { kind: 'pan' };
  }

  const sign = signAt(shown.signs, point);
  if (sign) {
    return pressSign(sign);
  }

  if (model.tool === 'note') {
    return { kind: 'note' };
  }

  const layer = layerAt(model.scene, scenePoint(point), isDrawnAt(model.scene));
  if (layer) {
    return pressLayer(event, layer);
  }

  return event.pointerType === 'mouse' ? { kind: 'box', isMore: event.shiftKey } : { kind: 'pan', isPress: true };
}

const straight = ([across, down]) => (Math.abs(across) > Math.abs(down) ? [across, 0] : [0, down]);

const MOVES = {
  pan: ({ view, from }, point) => scenesChanged({ view: { ...view, x: view.x + point.x - from.x, y: view.y + point.y - from.y } }),
  move({ from, isCopy }, point, event) {
    const by = [point.x - from.x, point.y - from.y].map((way) => Math.round(way / model.view.zoom));
    scenesChanged({ drag: { by: event.shiftKey ? straight(by) : by, isCopy } });
  },
  box: ({ from }, point) => scenesChanged({ marquee: boxBetween(scenePoint(from), scenePoint(point)) }),
  note: ({ from }, point) => scenesChanged({ marquee: boxBetween(scenePoint(from), scenePoint(point)), draft: null }),
  sign: (pressed, point) => pullSign(pressed, { x: (point.x - pressed.from.x) / model.view.zoom, y: (point.y - pressed.from.y) / model.view.zoom }),
};

function letAllGo() {
  gesture = null;
  scenesChanged({ drag: null, marquee: null, pulled: null });
}

function onDown(event) {
  if (!model.scene || !model.view || event.button === 2) {
    return;
  }

  const canvas = event.currentTarget;
  canvas.setPointerCapture(event.pointerId);
  const point = pointOn(canvas, event);
  fingers.set(event.pointerId, point);
  if (fingers.size === 2) {
    letAllGo();
    gesture = { kind: 'pinch', view: model.view, from: [...fingers.values()] };
  } else if (fingers.size === 1) {
    gesture = { from: point, view: model.view, isMoved: false, ...startOf(event, point) };
  }
}

function onMove(event) {
  if (!gesture || !fingers.has(event.pointerId)) {
    return;
  }

  const point = pointOn(event.currentTarget, event);
  fingers.set(event.pointerId, point);
  if (gesture.kind === 'pinch') {
    scenesChanged({ view: fingers.size === 2 ? pinchView(gesture.view, gesture.from, [...fingers.values()]) : model.view });

    return;
  }

  // A hand that trembles must not move a layer.
  gesture.isMoved ||= Math.hypot(point.x - gesture.from.x, point.y - gesture.from.y) >= STILL;
  if (gesture.isMoved) {
    MOVES[gesture.kind](gesture, point, event);
  }
}

function onUp(event) {
  fingers.delete(event.pointerId);
  const ended = gesture;
  gesture = null;
  if (event.type === 'pointercancel') {
    letAllGo();
  } else if (ended) {
    ENDS[ended.kind]?.(ended);
  }
}

export function listenToGestures() {
  const canvas = byId('scenes-canvas');
  canvas.addEventListener('pointerdown', onDown);
  canvas.addEventListener('pointermove', onMove);
  canvas.addEventListener('pointerup', onUp);
  canvas.addEventListener('pointercancel', onUp);
  canvas.addEventListener('wheel', (event) => wheel(event, pointOn(canvas, event)), { passive: false });
  canvas.addEventListener('dblclick', (event) => {
    const layer = model.view && layerAt(model.scene, scenePoint(pointOn(canvas, event)), isDrawnAt(model.scene));
    if (layer && model.tool === 'point') {
      openPicked(layer);
    }
  });
}
