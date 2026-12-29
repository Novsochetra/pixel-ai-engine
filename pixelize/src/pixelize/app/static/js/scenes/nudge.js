import { model, scenesChanged } from './model.js';
import { beforeEdits, send } from './requests.js';

// Arrow keys move the chosen layers at once on the page, and go out as one step when the keys rest.

const REST = 450;
let timer = 0;
let by = null;

function sendNudge() {
  clearTimeout(timer);
  const moved = by;
  by = null;
  if (moved && (moved[0] || moved[1])) {
    send([{ do: 'move', layers: [...model.selected], by: moved }]);
  }
}

export function nudge(right, down) {
  if (!model.selected.size) {
    return;
  }

  by = [(by?.[0] ?? 0) + right, (by?.[1] ?? 0) + down];
  scenesChanged({ drag: { by, isCopy: false } });
  clearTimeout(timer);
  timer = setTimeout(sendNudge, REST);
}

export const listenToNudges = () => beforeEdits(sendNudge);
