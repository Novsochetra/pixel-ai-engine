import { byId, pointOn } from '../dom.js';
import { pinchView, wheelZoom, zoomAround, zoomIn, zoomOut } from '../view.js';
import { placedAt } from './decor-facts.js';
import { boxBetween, showsRoom } from './facts.js';
import { layDecor, liftDecor, paintTo, sendPainted } from './laying.js';
import { chosenSet, model, tilesChanged } from './model.js';
import { drawStage, setView } from './stage.js';

// What a press on the room becomes until it is let go: a move of the view, a circle, a row of blocks,
// or a decor piece.

const SMALLEST_CIRCLE = 4;
const STILL = 5;
const fingers = new Map();
let gesture = null;

const roomPoint = ({ x, y }) => ({ x: (x - model.view.x) / model.view.zoom, y: (y - model.view.y) / model.view.zoom });

const MOVES = {
  move(_, point) {
    setView({ ...model.view, x: gesture.view.x + point.x - gesture.from.x, y: gesture.view.y + point.y - gesture.from.y });
  },
  circle(_, point) {
    model.draft = { box: boxBetween(roomPoint(gesture.from), roomPoint(point)), isDone: false };
    drawStage();
  },
  paint: (set, point) => paintTo(set, gesture, roomPoint(point)),
  press() {},
};

function kindOf(event, set, point) {
  if (event.button === 1 || model.tool === 'move') {
    return 'move';
  }

  if (model.tool === 'circle') {
    return 'circle';
  }

  if (!showsRoom(set, model.step)) {
    return 'move';
  }

  if (model.tool === 'air' && placedAt(set, roomPoint(point))) {
    return 'press';
  }

  return model.tool === 'decor' ? 'press' : 'paint';
}

function startPinch() {
  gesture = { kind: 'pinch', view: model.view, from: [...fingers.values()] };
  model.painted = [];
  model.draft = null;
}

function onDown(event) {
  const set = chosenSet();
  if (!set || !model.view) {
    return;
  }

  event.currentTarget.setPointerCapture(event.pointerId);
  const point = pointOn(event.currentTarget, event);
  fingers.set(event.pointerId, point);
  if (fingers.size === 2) {
    startPinch();

    return;
  }

  gesture = { kind: kindOf(event, set, point), from: point, view: model.view };
  if (gesture.kind === 'paint') {
    paintTo(set, gesture, roomPoint(point));
  }
}

function onMove(event) {
  model.hover = model.view && roomPoint(pointOn(event.currentTarget, event));
  drawStage();
  if (!gesture || !fingers.has(event.pointerId)) {
    return;
  }

  const point = pointOn(event.currentTarget, event);
  fingers.set(event.pointerId, point);
  if (gesture.kind === 'pinch') {
    setView(fingers.size === 2 ? pinchView(gesture.view, gesture.from, [...fingers.values()]) : model.view);
  } else {
    MOVES[gesture.kind](chosenSet(), point);
  }
}

function endCircle() {
  const [left, top, right, bottom] = model.draft?.box ?? [0, 0, 0, 0];
  const isBig = right - left >= SMALLEST_CIRCLE && bottom - top >= SMALLEST_CIRCLE;
  tilesChanged({ draft: isBig ? { ...model.draft, isDone: true } : null });
}

// A press that does not drag looks closer at that spot, or steps back with ⇧.
function lookAt(event, { from }) {
  const point = pointOn(event.currentTarget, event);
  if (Math.hypot(point.x - from.x, point.y - from.y) < STILL) {
    setView(zoomAround(model.view, (event.shiftKey ? zoomOut : zoomIn)(model.view.zoom), point.x, point.y));
  }
}

function onUp(event) {
  fingers.delete(event.pointerId);
  const ended = gesture;
  gesture = null;
  if (ended?.kind === 'paint') {
    sendPainted(chosenSet());
  } else if (ended?.kind === 'circle') {
    endCircle();
  } else if (ended?.kind === 'press' && event.type === 'pointerup') {
    const act = model.tool === 'decor' ? layDecor : liftDecor;
    act(chosenSet(), roomPoint(pointOn(event.currentTarget, event)));
  } else if (ended?.kind === 'move' && event.type === 'pointerup' && event.button === 0) {
    lookAt(event, ended);
  }
}

function onWheel(event) {
  if (!model.view) {
    return;
  }

  event.preventDefault();
  const point = pointOn(event.currentTarget, event);
  const isSideways = Math.abs(event.deltaX) > Math.abs(event.deltaY) && !event.ctrlKey;
  setView(isSideways ? { ...model.view, x: model.view.x - event.deltaX } : zoomAround(model.view, wheelZoom(model.view.zoom, event), point.x, point.y));
}

export function listenToGestures() {
  const canvas = byId('tiles-canvas');
  canvas.addEventListener('pointerdown', onDown);
  canvas.addEventListener('pointermove', onMove);
  canvas.addEventListener('pointerup', onUp);
  canvas.addEventListener('pointercancel', onUp);
  canvas.addEventListener('pointerleave', () => {
    model.hover = null;
    drawStage();
  });
  canvas.addEventListener('wheel', onWheel, { passive: false });
}
