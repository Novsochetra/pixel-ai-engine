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

function drawLabel(context, text, { mark, colour, ink }) {
  const width = context.measureText(text).width + PADDING * 2;
  const y = mark.y + mark.height + GAP;
  context.fillStyle = colour;
  context.fillRect(mark.x, y, width, LABEL);
  context.fillStyle = ink;
  context.fillText(text, mark.x + PADDING, y + LABEL / 2 + 1);
}

function drawMark(context, text, { mark, colour, ink }) {
  context.lineWidth = 4;
  context.strokeStyle = ink;
  context.strokeRect(mark.x, mark.y, mark.width, mark.height);
  context.lineWidth = 2;
  context.strokeStyle = colour;
  context.strokeRect(mark.x, mark.y, mark.width, mark.height);
  drawLabel(context, text, { mark, colour, ink });
}

const marksOf = ({ who, does, area, marks }) => marks ?? [{ area, text: `${who} ${does}` }];

export function drawSpot(context, doc, rect) {
  if (!doc.spot || showsTiles(doc)) {
    return;
  }

  const style = getComputedStyle(document.documentElement);
  const colours = { colour: style.getPropertyValue('--accent'), ink: style.getPropertyValue('--ink') };
  context.save();
  context.font = '600 12px Inter, sans-serif';
  context.textBaseline = 'middle';
  for (const { area, text } of marksOf(doc.spot)) {
    const mark = markAt(area, { shown: shownRect(doc), rect, zoom: doc.view.zoom });
    if (mark) {
      drawMark(context, text, { mark, ...colours });
    }
  }

  context.restore();
}
