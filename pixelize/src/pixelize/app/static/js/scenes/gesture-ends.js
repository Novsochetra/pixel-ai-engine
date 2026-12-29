import { layersInside } from './facts.js';
import { model, scenesChanged, select } from './model.js';
import { edit } from './requests.js';
import { dropSign } from './sign-pulls.js';

// What a press on the stage did, once it is let go.

const SMALLEST_NOTE = 4;

function endMove({ layer, wasChosen, isCopy, isMoved }) {
  if (!isMoved) {
    // A press on one of many chosen ones means that one.
    if (wasChosen && !model.selected.has(layer.group)) {
      select([layer.id]);
    }

    return;
  }

  const layers = [...model.selected];
  const { by } = model.drag;
  if (by[0] || by[1]) {
    edit([{ do: isCopy ? 'copy' : 'move', layers, by }], { selectMade: isCopy });
  } else {
    scenesChanged({ drag: null });
  }
}

function endBox({ isMore }) {
  const found = model.marquee ? layersInside(model.scene, model.marquee).map(({ id }) => id) : [];
  scenesChanged({ marquee: null, selected: new Set([...(isMore ? model.selected : []), ...found]) });
}

function endNote() {
  const box = model.marquee;
  const isBig = box && box.right - box.left >= SMALLEST_NOTE && box.bottom - box.top >= SMALLEST_NOTE;
  scenesChanged({ marquee: null, draft: isBig ? box : null });
}

export const ENDS = { move: endMove, box: endBox, note: endNote, sign: dropSign, pan: ({ isPress, isMoved }) => isPress && !isMoved && select([]) };
