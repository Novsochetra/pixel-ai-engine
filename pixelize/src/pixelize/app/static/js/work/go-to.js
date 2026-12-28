import { shownRect } from '../player/sheet.js';
import { box, fittedView } from '../stage.js';
import { state } from '../store.js';
import { moveView } from '../zoom-motion.js';
import { isBefore } from './compare.js';
import { showFrameWith, splitInMiddle, viewAround } from './view-around.js';

export function goTo(doc, area) {
  showFrameWith(doc, area);
  const view = viewAround(area, { shown: shownRect(doc), box: box(), least: fittedView(doc).zoom });
  if (isBefore()) {
    state.split = splitInMiddle(view, { shown: shownRect(doc), box: box() });
  }

  moveView(doc, view);
}
