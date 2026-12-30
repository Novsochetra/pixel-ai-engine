import { shownRect } from '../player/sheet.js';
import { overlapOf } from '../select/part.js';
import { showsTiles } from '../tiles.js';

const LABEL = 20;
const PADDING = 6;
const GAP = 3;

// Where the mark lies on the canvas, or null when the agent works in another frame.
export function markAt(area, { shown, rect, zoom }) {
  const part = area && overlapOf(area, shown);

  return part && {
    x: Math.round(rect.x + (part.x - shown.x) * zoom) - GAP,
    y: Math.round(rect.y + (part.y - shown.y) * zoom) - GAP,
    width: Math.round(part.width * zoom) + GAP * 2,
    height: Math.round(part.height * zoom) + GAP * 2,
  };
}

function drawLabel(context, text, { mark, colour, ink, index }) {
  const width = context.measureText(text).width + PADDING * 2;
  const y = mark.y + mark.height + GAP + index * LABEL;
  context.fillStyle = colour;
  context.fillRect(mark.x, y, width, LABEL);
  context.fillStyle = ink;
  context.fillText(text, mark.x + PADDING, y + LABEL / 2 + 1);
}

function drawMark(context, text, { mark, colour, ink, index }) {
  context.lineWidth = 4;
  context.strokeStyle = ink;
  context.strokeRect(mark.x, mark.y, mark.width, mark.height);
  context.lineWidth = 2;
  context.strokeStyle = colour;
  context.strokeRect(mark.x, mark.y, mark.width, mark.height);
  drawLabel(context, text, { mark, colour, ink, index });
}

const marksOf = ({ who, does, area, marks }) => marks ?? [{ area, text: `${who} ${does}` }];

function drawCursor(context, spot, view, index) {
  const hue = [...spot.who].reduce((n, c) => (n * 31 + c.charCodeAt(0)) % 360, 0);
  const colour = `hsl(${hue} 76% 36%)`;
  for (const { area, text } of marksOf(spot)) {
    const mark = markAt(area, view);
    if (mark) {
      drawMark(context, text, { mark, colour, ink: '#fff', index });
      context.fillStyle = colour;
      context.beginPath();
      context.moveTo(mark.x, mark.y);
      context.lineTo(mark.x - 12, mark.y - 4);
      context.lineTo(mark.x - 4, mark.y - 12);
      context.fill();
    }
  }
}

export function drawSpot(context, doc, rect) {
  if ((!doc.spot && !doc.cursors?.size && !doc.locks?.length) || showsTiles(doc)) {
    return;
  }

  const view = { shown: shownRect(doc), rect, zoom: doc.view.zoom };
  context.save();
  context.font = '600 12px Inter, sans-serif';
  context.textBaseline = 'middle';
  context.setLineDash([4, 3]);
  context.strokeStyle = '#e13e52';
  for (const area of doc.locks ?? []) {
    const mark = markAt(area, view);
    if (mark) context.strokeRect(mark.x, mark.y, mark.width, mark.height);
  }
  context.setLineDash([]);
  const spots = new Map(doc.cursors);
  if (doc.spot) spots.set(doc.spot.who, doc.spot);
  [...spots.values()].forEach((spot, i) => drawCursor(context, spot, view, i));
  context.restore();
}
