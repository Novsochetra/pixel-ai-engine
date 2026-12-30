import { setSpace } from './pointer.js';
import { canPaste } from './select/actions.js';
import { shownSelection } from './select/selection.js';
import { activeDoc, state } from './store.js';

const TOOLS = { b: 'pencil', e: 'eraser', i: 'picker', g: 'fill', h: 'hand', m: 'select' };
const MODES = { 1: 'pixel', 2: 'original', 3: 'split' };

const typing = (target) => ['INPUT', 'SELECT', 'TEXTAREA'].includes(target.tagName);

// Text keeps every key: ⌘Z there takes back a word, not the last stroke.
const isWriting = (target) => target.tagName === 'INPUT' && target.type === 'text';

function withCommand(event, actions) {
  const key = event.key.toLowerCase();
  const commands = {
    z: event.shiftKey ? actions.redo : actions.undo,
    y: actions.redo,
    o: actions.open,
    e: event.shiftKey ? actions.exportAll : actions.export,
    enter: actions.pixelize,
    "'": actions.toggleGrid,
  };

  return commands[key] || partCommand(event, actions);
}

// Text being typed keeps these keys, and so does the browser when there is nothing to copy or paste.
function partCommand(event, actions) {
  if (typing(event.target) || event.shiftKey) {
    return undefined;
  }

  const key = event.key.toLowerCase();
  const onPart = { c: actions.copyPart, x: actions.cutPart, d: actions.deselect };
  if (shownSelection() && onPart[key]) {
    return onPart[key];
  }

  return { a: activeDoc()?.pixels && actions.selectAll, v: canPaste() && actions.pastePart }[key];
}

const FAR = 8;

function partKey(event, actions) {
  const key = event.key.toLowerCase();
  const by = event.shiftKey ? FAR : 1;
  const ways = { arrowleft: [-by, 0], arrowright: [by, 0], arrowup: [0, -by], arrowdown: [0, by] };
  if (ways[key]) {
    return () => actions.nudgePart(...ways[key], event.repeat);
  }

  const flips = { h: 'horizontal', v: 'vertical' };
  if (event.shiftKey && flips[key]) {
    return () => actions.flipPart(flips[key]);
  }

  return { delete: actions.removePart, backspace: actions.removePart, escape: actions.deselect }[key];
}

function frameKey(event, actions) {
  const nudges = { arrowleft: [-1, 0], arrowright: [1, 0], arrowup: [0, -1], arrowdown: [0, 1] };
  const key = event.key.toLowerCase();
  if (event.shiftKey) {
    return nudges[key] && (() => actions.nudgeFrame(...nudges[key]));
  }

  return { p: actions.togglePlay, o: actions.toggleOnion, n: !event.repeat && actions.addFrame, arrowleft: actions.previousFrame, arrowright: actions.nextFrame }[key];
}

// An open menu has its own keys: Esc closes it, and the art under it must not move.
const isMenuOpen = () => Boolean(document.querySelector('.menu:popover-open, dialog[open]'));

function plain(event, actions) {
  if (isMenuOpen()) {
    return undefined;
  }

  const key = event.key.toLowerCase();
  const onPart = shownSelection() && partKey(event, actions);
  if (onPart) {
    return onPart;
  }

  const onFrame = activeDoc()?.sheet && frameKey(event, actions);
  if (onFrame) {
    return onFrame;
  }

  if (TOOLS[key]) {
    return () => actions.tool(TOOLS[key]);
  }

  if (MODES[key]) {
    return () => actions.mode(MODES[key]);
  }

  return { '+': actions.zoomIn, '=': actions.zoomIn, '-': actions.zoomOut, 0: actions.fit, c: actions.toggleBefore, x: actions.swapColours, d: actions.resetColours, f: actions.toggleFrames, t: actions.toggleTiles, '[': actions.previousArt, ']': actions.nextArt }[key];
}

// Single letters choose tools as in other pixel editors; ⌘ or Ctrl with a letter runs a command.
export function listenToKeys(actions) {
  window.addEventListener('keydown', (event) => {
    // The editor is covered, so a key there would change a picture nobody sees.
    if (state.page !== 'editor' || isWriting(event.target)) {
      return;
    }

    if (event.key === ' ' && !typing(event.target)) {
      event.preventDefault();
      setSpace(true);

      return;
    }

    const command = event.metaKey || event.ctrlKey ? withCommand(event, actions) : plain(event, actions);
    if (command && (event.metaKey || event.ctrlKey || !typing(event.target))) {
      event.preventDefault();
      command();
    }
  });

  window.addEventListener('keyup', (event) => event.key === ' ' && setSpace(false));
}
