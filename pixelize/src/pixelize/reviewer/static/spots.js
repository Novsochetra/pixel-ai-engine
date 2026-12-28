import { shownRect } from '/js/player/sheet.js';
import { overlapOf } from '/js/select/part.js';
import { shownSelection } from '/js/select/selection.js';

// What the person sees is what is reviewed: the selected part, or else the frame or picture that
// shows. A part moved over the edge of its frame must not take the next frame's pixels with it.
export function reviewedArea(doc) {
  const shown = shownRect(doc);

  return overlapOf(shownSelection()?.area ?? shown, shown);
}
