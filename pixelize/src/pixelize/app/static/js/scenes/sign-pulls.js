import { model, scenesChanged } from './model.js';
import { edit } from './requests.js';
import { openMark } from './zones.js';

// Taking hold of a sign moves what it names. A press on it opens that.

export const pressSign = (sign) => ({ kind: 'sign', sign });

export function pullSign({ sign }, { x, y }) {
  if (sign.kind !== 'note') {
    scenesChanged({ pulled: { id: sign.id, x: Math.round(sign.x + x), y: sign.kind === 'frame' ? Math.round(sign.y + y) : 0 } });
  }
}

function open({ kind, id }) {
  if (kind === 'note') {
    scenesChanged({ note: id, side: 'notes', isSideShown: true });
  } else if (kind === 'mark') {
    openMark(id);
  }
}

export async function dropSign({ sign, isMoved }) {
  const { pulled } = model;
  if (!isMoved || !pulled) {
    open(sign);

    return;
  }

  const { x, y } = pulled;
  await edit([sign.kind === 'frame' ? { do: 'canvas', frame_x: x, frame_y: y } : { do: 'mark', mark: sign.id, x }]);
  scenesChanged({ pulled: null });
}
