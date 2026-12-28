import { byId, pointOn } from '/shared/js/dom.js';
import { stopCircling, zoomStep } from './acts.js';
import { boxBetween, notePlace } from './circle.js';
import { drawStage } from './show.js';
import { stageSize } from './stage.js';
import { state } from './state.js';
import { moved, toStage, toWorld } from './view.js';

const NOTCH = 60;
const stage = byId('stage');
let drag = null;
let turned = 0;

const isPicture = (target) => !target.closest('button, .tools, .note, .toast');

function askWhatIsWrong() {
  const note = byId('note');
  note.hidden = false;
  const size = { width: note.offsetWidth, height: note.offsetHeight };
  const { x, y } = notePlace(toStage(state.view, state.circle), size, stageSize());
  note.style.left = `${x}px`;
  note.style.top = `${y}px`;
  byId('words').focus();
}

function press(event) {
  if (event.button !== 0 || !isPicture(event.target)) {
    return;
  }

  stage.setPointerCapture(event.pointerId);
  const point = pointOn(stage, event);
  drag = { last: point, start: toWorld(state.view, point) };
  if (state.circling) {
    byId('note').hidden = true;
  }
}

function move(event) {
  if (!drag) {
    return;
  }

  const point = pointOn(stage, event);
  if (state.circling) {
    state.circle = boxBetween(drag.start, toWorld(state.view, point), state.view.zoom);
  } else {
    state.whole = false;
    state.view = moved(state.view, point.x - drag.last.x, point.y - drag.last.y);
    drag.last = point;
  }

  drawStage();
}

function lift(event) {
  if (drag && state.circling) {
    state.circle = boxBetween(drag.start, toWorld(state.view, pointOn(stage, event)), state.view.zoom);
    drawStage();
    askWhatIsWrong();
  }

  drag = null;
}

// A trackpad sends many small turns and a mouse one large one; both make one step per notch.
function wheel(event) {
  event.preventDefault();
  if (!byId('note').hidden) {
    return;
  }

  turned += event.deltaY * (event.deltaMode === 1 ? 20 : 1);
  if (Math.abs(turned) >= NOTCH) {
    zoomStep(turned < 0, pointOn(stage, event));
    turned = 0;
  }
}

export function listenToPointer() {
  stage.addEventListener('pointerdown', press);
  stage.addEventListener('pointermove', move);
  stage.addEventListener('pointerup', lift);
  stage.addEventListener('pointercancel', () => {
    drag = null;
    if (state.circling) {
      stopCircling();
    }
  });
  stage.addEventListener('wheel', wheel, { passive: false });
}
