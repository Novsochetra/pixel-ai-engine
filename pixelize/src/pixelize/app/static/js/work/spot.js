import { changed, state } from '../store.js';
import { changesBetween, keepBefore } from './before.js';

// Where an agent works in a picture right now: { who, does, area }. `area` can be empty. An agent that
// works in more than one place has `marks` too: [{ area, text }].

// An agent does not say when it stops, and it can think for some minutes between two steps.
const FORGET_AFTER = 4 * 60 * 1000;

export function setSpot(doc, spot) {
  doc.spot = spot;
  changed();
}

export function endSpot(doc) {
  if (doc.spot) {
    setSpot(doc, null);
  }
}

export function showSpot(doc, spot) {
  setSpot(doc, spot);
  setTimeout(() => {
    if (doc.spot === spot && state.docs.includes(doc)) {
      endSpot(doc);
    }
  }, FORGET_AFTER);
}

export const nameOf = (agent) => agent || 'Claude';

// Called once the new pixels are in the picture.
export function noteDraw(doc, before, agent) {
  if (before.width !== doc.pixels.width || before.height !== doc.pixels.height) {
    return;
  }

  keepBefore(doc, before);
  showSpot(doc, { who: nameOf(agent), does: 'drew here', area: changesBetween(before, doc.pixels).area });
}
