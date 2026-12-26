import { setSpace } from './pointer.js';
import { activeDoc, state } from './store.js';

const TOOLS = { b: 'pencil', e: 'eraser', i: 'picker', g: 'fill', h: 'hand' };
const MODES = { 1: 'pixel', 2: 'original', 3: 'split' };

const typing = (target) => ['INPUT', 'SELECT', 'TEXTAREA'].includes(target.tagName);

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

  return commands[key];
}

function frameKey(event, actions) {
  const nudges = { arrowleft: [-1, 0], arrowright: [1, 0], arrowup: [0, -1], arrowdown: [0, 1] };
  const key = event.key.toLowerCase();
  if (event.shiftKey) {
    return nudges[key] && (() => actions.nudgeFrame(...nudges[key]));
  }

  return { p: actions.togglePlay, o: actions.toggleOnion, arrowleft: actions.previousFrame, arrowright: actions.nextFrame }[key];
}

function plain(event, actions) {
  const key = event.key.toLowerCase();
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

  return { '+': actions.zoomIn, '=': actions.zoomIn, '-': actions.zoomOut, 0: actions.fit, x: actions.swapColours, d: actions.resetColours, f: actions.toggleFrames }[key];
}

// Single letters choose tools as in other pixel editors; ⌘ or Ctrl with a letter runs a command.
export function listenToKeys(actions) {
  window.addEventListener('keydown', (event) => {
    // The editor is covered, so a key there would change a picture nobody sees.
    if (state.page === 'agents') {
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
