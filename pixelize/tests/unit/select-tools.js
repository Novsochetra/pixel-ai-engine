import { beginSelect, dragSelect, endSelect } from '../../src/pixelize/app/static/js/select/gesture.js';
import { selectArea, selectionOf } from '../../src/pixelize/app/static/js/select/selection.js';
import { state } from '../../src/pixelize/app/static/js/store.js';

export function open(doc, area) {
  Object.assign(state, { docs: [doc], activeId: doc.id, tool: 'select', mode: 'pixel' });
  if (area) {
    selectArea(doc, area);
  }

  return doc;
}

export const at = (x, y) => ({ x, y });

export function drag(doc, points, isCopy = false) {
  const gesture = beginSelect(doc, points[0], isCopy);
  points.slice(1).forEach((point) => dragSelect(doc, gesture, point));
  endSelect(doc, gesture);

  return gesture;
}

export const areaOf = (doc) => {
  const { x, y, width, height } = selectionOf(doc).area;

  return [x, y, width, height];
};
