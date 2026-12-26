// The places a review named, on the canvas. No imports: they are served from another folder than the
// editor's own modules.

const LABEL = 16;

function overlapOf([left, top, right, bottom], frame) {
  const x = Math.max(left, frame.x);
  const y = Math.max(top, frame.y);
  const width = Math.min(right + 1, frame.x + frame.width) - x;
  const height = Math.min(bottom + 1, frame.y + frame.height) - y;

  return width > 0 && height > 0 ? { x, y, width, height } : null;
}

// Only a place in the frame that shows has a mark, as the next frame's would lie on the wrong drawing.
export function marksOn(places, { shown, rect, zoom }) {
  return places.flatMap((place, index) => {
    const area = overlapOf(place.area, shown);
    if (!area) {
      return [];
    }

    const x = Math.round(rect.x + (area.x - shown.x) * zoom);
    const y = Math.round(rect.y + (area.y - shown.y) * zoom);

    return [{ index, x, y, width: Math.round(area.width * zoom), height: Math.round(area.height * zoom) }];
  });
}

export const movedPlaces = (places, { x, y }) =>
  places.map((place) => {
    const [left, top, right, bottom] = place.area;

    return { ...place, area: [left + x, top + y, right + x, bottom + y] };
  });

// The view stays when the mark is on the screen already; else the mark comes to the middle.
export function viewOn([left, top, right, bottom], { shown, view, box }) {
  const { zoom } = view;
  const x = (left - shown.x) * zoom;
  const y = (top - shown.y) * zoom;
  const width = (right + 1 - left) * zoom;
  const height = (bottom + 1 - top) * zoom;
  const isSeen = view.x + x >= 0 && view.y + y >= 0 && view.x + x + width <= box.width && view.y + y + height <= box.height;

  return isSeen ? view : { zoom, x: Math.round((box.width - width) / 2 - x), y: Math.round((box.height - height) / 2 - y) };
}

function drawMark(context, mark, { colour, ink, isChosen }) {
  const { x, y, width, height } = mark;
  context.lineWidth = isChosen ? 5 : 4;
  context.strokeStyle = ink;
  context.strokeRect(x, y, width, height);
  context.lineWidth = isChosen ? 3 : 2;
  context.strokeStyle = colour;
  context.strokeRect(x, y, width, height);

  context.fillStyle = colour;
  context.fillRect(x - 1, y - LABEL, LABEL, LABEL);
  context.fillStyle = ink;
  context.fillText(String(mark.index + 1), x - 1 + LABEL / 2, y - LABEL / 2 + 1);
}

export function drawMarks(context, marks, { colour, ink, chosen }) {
  context.save();
  context.font = '700 11px Inter, sans-serif';
  context.textAlign = 'center';
  context.textBaseline = 'middle';
  const last = marks.filter(({ index }) => index === chosen);
  for (const mark of [...marks.filter(({ index }) => index !== chosen), ...last]) {
    context.globalAlpha = chosen === null || mark.index === chosen ? 1 : 0.4;
    drawMark(context, mark, { colour, ink, isChosen: mark.index === chosen });
  }

  context.restore();
}
