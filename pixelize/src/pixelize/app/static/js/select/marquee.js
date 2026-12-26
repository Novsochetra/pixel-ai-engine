import { shownRect } from '../player/sheet.js';
import { shownSelection } from './selection.js';

// White dashes on black, so the line shows on any colour of art.
export function drawMarquee(context, doc, rect) {
  const selection = shownSelection();
  if (!selection) {
    return;
  }

  const { zoom } = doc.view;
  const shown = shownRect(doc);
  const { area } = selection;
  const box = [
    Math.round(rect.x + (area.x - shown.x) * zoom) - 0.5,
    Math.round(rect.y + (area.y - shown.y) * zoom) - 0.5,
    Math.round(area.width * zoom) + 1,
    Math.round(area.height * zoom) + 1,
  ];

  context.save();
  context.lineWidth = 1;
  context.strokeStyle = 'rgb(0 0 0)';
  context.strokeRect(...box);
  context.setLineDash([4, 4]);
  context.strokeStyle = 'rgb(255 255 255)';
  context.strokeRect(...box);
  context.restore();
}
