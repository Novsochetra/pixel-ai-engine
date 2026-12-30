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

export function endSpot(doc, who = doc.spot?.who) {
  doc.cursors?.delete(who);
  if (doc.spot?.who === who) {
    doc.spot = [...(doc.cursors?.values() ?? [])].at(-1) ?? null;
  }
  changed();
}

export function showSpot(doc, spot) {
  doc.cursors ??= new Map();
  doc.cursors.delete(spot.who);
  doc.cursors.set(spot.who, spot);
  setSpot(doc, spot);
  setTimeout(() => {
    if (doc.cursors.get(spot.who) === spot && state.docs.includes(doc)) {
      endSpot(doc, spot.who);
    }
  }, FORGET_AFTER);
}

export const nameOf = (agent) => agent || 'Agent';

// Called once the new pixels are in the picture.
export function noteDraw(doc, before, agent) {
  if (before.width !== doc.pixels.width || before.height !== doc.pixels.height) {
    return;
  }

  keepBefore(doc, before);
  showSpot(doc, { who: nameOf(agent), does: 'drew here', area: changesBetween(before, doc.pixels).area });
}
