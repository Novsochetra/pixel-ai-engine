import { byId, el, icon, pointOn } from '../dom.js';
import { tip } from '../tips.js';
import { model, scenesChanged } from './model.js';
import { farthest, inReach, walked } from './scroll.js';
import { screenView } from './screen-view.js';
import { drawStage } from './stage.js';

// The scene as the game shows it: only the game's screen, which one drags along or lets walk by itself.

const PIXELS_A_SECOND = 90;
const NUDGE = 8;
const LONGEST_STEP = 0.1;

let walk = { at: 0, way: 1 };
let lastTime = 0;
let held = null;

export const isScrolling = () => Boolean(model.scroll && model.scene);

// Only the stage and its controls: drawing the lists again at each step would make it stutter.
function showAt(at) {
  model.scroll = { ...model.scroll, at };
  renderScroll();
  drawStage();
}

export function goAlong(at) {
  walk = { ...walk, at: inReach(model.scene, at) };
  showAt(walk.at);
}

function step(time) {
  if (!isScrolling() || !model.scroll.isPlaying || byId('scenes-page').hidden) {
    return;
  }

  const seconds = Math.min((time - lastTime) / 1000, LONGEST_STEP);
  lastTime = time;
  walk = walked(walk, model.scene, seconds * PIXELS_A_SECOND);
  showAt(Math.round(walk.at));
  requestAnimationFrame(step);
}

export function playOrPause() {
  const isPlaying = !model.scroll.isPlaying;
  scenesChanged({ scroll: { ...model.scroll, isPlaying } });
  if (isPlaying) {
    walk = { ...walk, at: model.scroll.at };
    lastTime = performance.now();
    requestAnimationFrame(step);
  }
}

export function openScroll(at = model.scene.frame_x) {
  walk = { at: inReach(model.scene, at), way: 1 };
  scenesChanged({ scroll: { at: walk.at, isPlaying: false }, tool: 'point', draft: null, marquee: null });
}

export const closeScroll = () => scenesChanged({ scroll: null });

export const toggleScroll = () => (model.scroll ? closeScroll() : openScroll());

export const SCROLL_KEYS = {
  ' ': playOrPause,
  escape: closeScroll,
  arrowleft: () => goAlong(model.scroll.at - NUDGE),
  arrowright: () => goAlong(model.scroll.at + NUDGE),
  home: () => goAlong(0),
  end: () => goAlong(farthest(model.scene)),
};

function hold(event) {
  held = { x: pointOn(event.currentTarget, event).x, at: model.scroll.at };
  event.currentTarget.setPointerCapture(event.pointerId);
  scenesChanged({ scroll: { ...model.scroll, isPlaying: false } });
}

function drag(event) {
  if (held) {
    goAlong(held.at - (pointOn(event.currentTarget, event).x - held.x) / screenView(model.scene, 0).zoom);
  }
}

function roll(event) {
  event.preventDefault();
  goAlong(model.scroll.at + (Math.abs(event.deltaX) > Math.abs(event.deltaY) ? event.deltaX : event.deltaY));
}

const letGo = () => {
  held = null;
};

const DOES = { pointerdown: hold, pointermove: drag, pointerup: letGo, pointercancel: letGo, wheel: roll, dblclick: () => {} };

function buildControls() {
  const play = el('button', { class: 'icon-button', id: 'scenes-play', type: 'button', onClick: playOrPause });
  const way = el('input', { id: 'scenes-way', type: 'range', min: '0', step: '1', 'aria-label': 'Where the screen is', onInput: ({ target }) => goAlong(Number(target.value)) });
  const close = el('button', { class: 'text-button', id: 'scenes-scroll-close', type: 'button', onClick: closeScroll }, 'Close');
  tip(close, { name: 'Back to the scene', key: 'Esc' });
  byId('scenes-scroll').append(play, way, el('output', { id: 'scenes-at' }), close);
}

export function renderScroll() {
  byId('scenes-scroll').hidden = !isScrolling();
  byId('scenes-canvas').dataset.scroll = String(isScrolling());
  if (!isScrolling()) {
    return;
  }

  const { at, isPlaying } = model.scroll;
  byId('scenes-play').replaceChildren(icon(isPlaying ? 'i-pause' : 'i-play'));
  tip(byId('scenes-play'), { name: isPlaying ? 'Stop' : 'Play', key: 'Space', words: 'The screen walks to the end of the scene and back.' });
  Object.assign(byId('scenes-way'), { max: String(farthest(model.scene)), value: String(at) });
  byId('scenes-at').textContent = `x ${at}`;
}

// While the scene scrolls a hand on the stage moves the screen, and nothing else hears of it.
export function listenToScroll() {
  buildControls();
  for (const [name, act] of Object.entries(DOES)) {
    byId('scenes-canvas').addEventListener(name, (event) => {
      if (isScrolling()) {
        event.stopImmediatePropagation();
        act(event);
      }
    }, { capture: true, passive: false });
  }
}
