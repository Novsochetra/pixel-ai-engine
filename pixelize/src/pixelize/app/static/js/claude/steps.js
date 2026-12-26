import { CLEAR, keyOf, rgbOf } from '../colour.js';
import { colourAt, copyBuffer, floodFill, inside, line, moveArea, paint } from '../pixels.js';

// The drawing steps Claude sends. They come from outside the editor, so each is checked, and a wrong
// one says what to send instead.

function colourOf(text) {
  if (text === 'clear') {
    return CLEAR;
  }

  if (!/^#[0-9a-f]{6}$/i.test(text ?? '')) {
    throw new Error(`a colour is "#rrggbb" or "clear", not ${JSON.stringify(text)}`);
  }

  return rgbOf(text);
}

function whole(values, count, name) {
  if (!Array.isArray(values) || values.length !== count || !values.every(Number.isInteger)) {
    throw new Error(`"${name}" needs ${count} whole numbers`);
  }

  return values;
}

function paintInside(buffer, x, y, colour) {
  if (inside(buffer, x, y)) {
    paint(buffer, x, y, colour);
  }
}

function pixels(buffer, { colour, points }) {
  const chosen = colourOf(colour);
  if (!Array.isArray(points)) {
    throw new Error('"points" needs a list of [x, y]');
  }

  for (const point of points) {
    const [x, y] = whole(point, 2, 'points');
    paintInside(buffer, x, y, chosen);
  }
}

function straightLine(buffer, { colour, from, to }) {
  const chosen = colourOf(colour);
  for (const [x, y] of line(...whole(from, 2, 'from'), ...whole(to, 2, 'to'))) {
    paintInside(buffer, x, y, chosen);
  }
}

// An area is kept to the picture, so a huge one does not loop over pixels that are not there.
function eachInArea(buffer, area, visit) {
  const [left, top, right, bottom] = whole(area, 4, 'area');
  for (let y = Math.max(0, top); y <= Math.min(bottom, buffer.height - 1); y += 1) {
    for (let x = Math.max(0, left); x <= Math.min(right, buffer.width - 1); x += 1) {
      visit(x, y);
    }
  }
}

function rectangle(buffer, { colour, area, outline = false }) {
  const chosen = colourOf(colour);
  const [left, top, right, bottom] = whole(area, 4, 'area');
  const onEdge = (x, y) => x === left || x === right || y === top || y === bottom;
  eachInArea(buffer, area, (x, y) => {
    if (!outline || onEdge(x, y)) {
      paint(buffer, x, y, chosen);
    }
  });
}

function fill(buffer, { colour, at }) {
  const [x, y] = whole(at, 2, 'at');
  if (!inside(buffer, x, y)) {
    throw new Error(`"at" is outside the picture of ${buffer.width}x${buffer.height}`);
  }

  floodFill(buffer, x, y, colourOf(colour));
}

// All colours change at once, so a pair can be swapped without the second change undoing the first.
function recolour(buffer, { colours, area = [0, 0, buffer.width - 1, buffer.height - 1] }) {
  const changes = new Map(Object.entries(colours ?? {}).map(([from, to]) => [keyOf(colourOf(from)), colourOf(to)]));
  eachInArea(buffer, area, (x, y) => {
    const change = changes.get(keyOf(colourAt(buffer, x, y)));
    if (change) {
      paint(buffer, x, y, change);
    }
  });
}

function stamp(buffer, { at, rows, key }) {
  const [left, top] = whole(at, 2, 'at');
  if (!Array.isArray(rows) || !rows.every((row) => typeof row === 'string')) {
    throw new Error('"rows" needs a list of texts, one letter per pixel');
  }

  const colours = new Map(Object.entries(key ?? {}).map(([letter, colour]) => [letter, colourOf(colour)]));
  colours.set('_', CLEAR);
  rows.forEach((row, y) => [...row].forEach((letter, x) => {
    if (letter !== '.' && !colours.has(letter)) {
      throw new Error(`"key" has no colour for the letter "${letter}"`);
    }

    if (letter !== '.') {
      paintInside(buffer, left + x, top + y, colours.get(letter));
    }
  }));
}

function move(buffer, { area, by }) {
  const [left, top, right, bottom] = whole(area, 4, 'area');
  const x = Math.max(0, left);
  const y = Math.max(0, top);
  const width = Math.min(right, buffer.width - 1) - x + 1;
  const height = Math.min(bottom, buffer.height - 1) - y + 1;
  moveArea(buffer, { x, y, width, height }, ...whole(by, 2, 'by'));
}

const STEPS = { pixels, line: straightLine, rectangle, fill, recolour, stamp, move };

// Drawn on a copy, so a wrong step leaves the picture as it was instead of half drawn.
export function drawSteps(buffer, steps) {
  const drawn = copyBuffer(buffer);
  steps.forEach((step, i) => {
    try {
      if (!Object.hasOwn(STEPS, step?.do)) {
        throw new Error(`"do" is one of ${Object.keys(STEPS).join(', ')}`);
      }

      STEPS[step.do](drawn, step);
    } catch (error) {
      throw new Error(`Step ${i + 1}: ${error.message}. Nothing was drawn.`, { cause: error });
    }
  });

  return drawn;
}
