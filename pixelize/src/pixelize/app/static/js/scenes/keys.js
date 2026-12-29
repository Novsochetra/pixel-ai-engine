import { pickTool, redo, selectAll, undo } from './acts.js';
import { EVERY } from './bar-facts.js';
import { lookCloser, showScreen, showWhole, stepBack } from './camera.js';
import { setSpace } from './gestures.js';
import { model, scenesChanged } from './model.js';
import { nudge } from './nudge.js';
import { isScrolling, SCROLL_KEYS } from './scroll-view.js';

const FAR = 8;
const WAYS = { arrowleft: [-1, 0], arrowright: [1, 0], arrowup: [0, -1], arrowdown: [0, 1] };

const run = (id) => () => {
  const entry = EVERY.find((each) => each.id === id);
  if (!entry.can || entry.can()) {
    entry.run();
  }
};

// Esc goes back one thing at a time.
function leave() {
  if (model.draft || model.tool !== 'point') {
    pickTool('point')();
  } else {
    scenesChanged({ selected: new Set(), note: null });
  }
}

const PLAIN = {
  v: run('point'), h: run('hand'), n: run('note'), a: run('add'), e: run('pixels'), enter: run('pixels'), r: run('swap'), m: run('mirror'), s: run('screen'), p: run('scroll'), o: run('notes'), l: run('layers'),
  ']': run('forward'), '[': run('backward'), '}': run('front'), '{': run('back'), backspace: run('remove'), delete: run('remove'), escape: leave,
  '+': lookCloser, '=': lookCloser, '-': stepBack, 0: showWhole, 1: showScreen,
};
const WITH_COMMAND = { d: run('copy'), g: run('group'), a: selectAll, z: undo, y: redo, 'shift+z': redo };

function actOf(event) {
  const key = event.key.toLowerCase();
  if (isScrolling() && SCROLL_KEYS[key]) {
    return SCROLL_KEYS[key];
  }

  if (key === ' ') {
    return () => setSpace(true);
  }

  if (event.metaKey || event.ctrlKey) {
    return WITH_COMMAND[event.shiftKey ? `shift+${key}` : key];
  }

  if (WAYS[key]) {
    return () => nudge(...WAYS[key].map((way) => way * (event.shiftKey ? FAR : 1)));
  }

  return PLAIN[key];
}

const isBusy = ({ target }) => (['INPUT', 'SELECT', 'TEXTAREA'].includes(target.tagName) && target.type !== 'range') || Boolean(document.querySelector('dialog[open], .menu:popover-open'));

// Enter and Space on a button press that button.
const isForButton = ({ key, target }) => ['Enter', ' '].includes(key) && target.closest('button, summary');

export function listenToSceneKeys(isOpen) {
  window.addEventListener('keydown', (event) => {
    if (!isOpen() || isBusy(event) || isForButton(event)) {
      return;
    }

    const act = actOf(event);
    if (act) {
      event.preventDefault();
      act();
    }
  });
  window.addEventListener('keyup', ({ key }) => key === ' ' && setSpace(false));
  window.addEventListener('blur', () => setSpace(false));
}
