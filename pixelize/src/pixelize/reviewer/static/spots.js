import { pause } from '/js/player/playback.js';
import { chooseFrameAt, shownRect, within } from '/js/player/sheet.js';
import { overlapOf } from '/js/select/part.js';
import { shownSelection } from '/js/select/selection.js';
import { viewOn } from './marks.js';

// What the person sees is what is reviewed: the selected part, or else the frame or picture that
// shows. A part moved over the edge of its frame must not take the next frame's pixels with it.
export function reviewedArea(doc) {
  const shown = shownRect(doc);

  return overlapOf(shownSelection()?.area ?? shown, shown);
}

// Goes to a place's frame, out of the repeated tiles, and gives the view that shows its mark.
export function viewOfPlace(doc, { area }, { view, box }) {
  const [left, top] = area;
  doc.tiled = false;
  if (doc.sheet && !within(shownRect(doc), left, top)) {
    pause();
    chooseFrameAt(doc, left, top);
  }

  return viewOn(area, { shown: shownRect(doc), view, box });
}
