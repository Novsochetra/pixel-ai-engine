import assert from 'node:assert/strict';
import { describe, it } from 'node:test';
import { drawSteps } from '../../src/pixelize/app/static/js/claude/steps.js';
import { createHistory } from '../../src/pixelize/app/static/js/history.js';
import { colourAt, makeBuffer, moveArea, paint } from '../../src/pixelize/app/static/js/pixels.js';
import { drawnPart, guessGrid, inkOf, stripsOf } from '../../src/pixelize/app/static/js/player/grid.js';
import { chooseFrameAt, chooseRow, frameIndex, framesOf, openSheet, pixelAt, shownRect, stepFrame } from '../../src/pixelize/app/static/js/player/sheet.js';
import { beginStroke, continueStroke } from '../../src/pixelize/app/static/js/tools.js';

const RED = [200, 30, 30, 255];
const PAPER = [240, 240, 230, 255];

function box(buffer, left, top, width, height, colour = RED) {
  for (let y = top; y < top + height; y += 1) {
    for (let x = left; x < left + width; x += 1) {
      paint(buffer, x, y, colour);
    }
  }
}

// Frames of 32 x 24 with a figure standing in the middle of each; `counts` says how many each row has.
function sheet(columns, counts, background) {
  const buffer = makeBuffer(columns * 32, counts.length * 24);
  if (background) {
    box(buffer, 0, 0, buffer.width, buffer.height, background);
  }

  counts.forEach((count, row) => {
    for (let column = 0; column < count; column += 1) {
      box(buffer, column * 32 + 11, row * 24 + 4 + (column % 2), 11, 17);
    }
  });

  return buffer;
}

const doc = (pixels) => ({ pixels, version: 1, history: createHistory(), view: { zoom: 4, x: 10, y: 20 } });

describe('the frames of a sheet', () => {
  it('are found, with rows of their own lengths', () => {
    assert.deepEqual(guessGrid(inkOf(sheet(6, [4, 6, 3]))), { columns: 6, rows: 3 });
  });

  it('end at the last one drawn in each row, and leave out an empty row', () => {
    const strips = stripsOf(inkOf(sheet(6, [4, 0, 6])), { columns: 6, rows: 3 });

    assert.deepEqual(strips.map(({ row, frames }) => [row, frames.length]), [[0, 4], [2, 6]]);
  });

  it('are found on a background of one colour too', () => {
    assert.deepEqual(guessGrid(inkOf(sheet(5, [5, 2], PAPER))), { columns: 5, rows: 2 });
  });

  it('are square when they touch', () => {
    const buffer = makeBuffer(96, 24);
    box(buffer, 0, 10, 96, 10);

    assert.deepEqual(guessGrid(inkOf(buffer)), { columns: 4, rows: 1 });
  });

  it('are the whole picture when it is one figure, or empty', () => {
    assert.deepEqual(guessGrid(inkOf(sheet(1, [1]))), { columns: 1, rows: 1 });
    assert.equal(stripsOf(inkOf(makeBuffer(40, 30)), { columns: 2, rows: 1 })[0].frames.length, 1);
  });

  it('are shown by the part any of them draws on', () => {
    const map = inkOf(sheet(4, [4]));
    const [{ frames }] = stripsOf(map, { columns: 4, rows: 1 });

    assert.deepEqual(drawnPart(map, frames), { x: 11, y: 4, width: 11, height: 18 });
  });
});

describe('a picture shown as frames', () => {
  it('steps through a row and round again', () => {
    const picture = doc(sheet(6, [4, 6]));
    openSheet(picture);
    stepFrame(picture, -1);
    assert.equal(frameIndex(picture), 3);

    stepFrame(picture, 1);
    assert.deepEqual(shownRect(picture), { x: 0, y: 0, width: 32, height: 24 });

    chooseRow(picture, 'all');
    assert.equal(framesOf(picture).length, 10);
  });

  it('goes to the frame at a spot of the sheet', () => {
    const picture = doc(sheet(6, [4, 6]));
    openSheet(picture);
    chooseFrameAt(picture, 70, 30);

    assert.deepEqual([picture.sheet.row, picture.sheet.index], [1, 2]);
    chooseFrameAt(picture, 180, 5);
    assert.deepEqual([picture.sheet.row, picture.sheet.index], [1, 2]);
  });

  it('reads a point on the canvas as a pixel of the sheet', () => {
    const picture = doc(sheet(6, [4, 6]));
    openSheet(picture);
    chooseFrameAt(picture, 70, 30);
    picture.view = { zoom: 4, x: 10, y: 20 };

    assert.deepEqual(pixelAt(picture, { x: 10 + 4 * 3, y: 20 + 4 * 2 }), { x: 64 + 3, y: 24 + 2 });
  });

  it('is drawn on only inside the frame that shows', () => {
    const picture = doc(sheet(4, [4]));
    openSheet(picture);
    beginStroke(picture, 'pencil', { x: 30, y: 1 }, PAPER);
    continueStroke(picture, 'pencil', { x: 30, y: 1 }, { x: 40, y: 1 }, PAPER);
    assert.deepEqual(colourAt(picture.pixels, 31, 1), PAPER);
    assert.equal(colourAt(picture.pixels, 32, 1)[3], 0);

    beginStroke(picture, 'fill', { x: 0, y: 23 }, RED);
    assert.deepEqual(colourAt(picture.pixels, 31, 23), RED);
    assert.equal(colourAt(picture.pixels, 32, 23)[3], 0);
  });
});

describe('moving a drawing', () => {
  it('keeps to its area, and loses what goes over the edge', () => {
    const buffer = makeBuffer(6, 2);
    paint(buffer, 0, 0, RED);
    paint(buffer, 2, 1, PAPER);
    paint(buffer, 3, 0, PAPER);
    moveArea(buffer, { x: 0, y: 0, width: 3, height: 2 }, 1, 0);

    assert.deepEqual(colourAt(buffer, 1, 0), RED);
    assert.equal(colourAt(buffer, 0, 0)[3], 0);
    assert.deepEqual(colourAt(buffer, 3, 0), PAPER);
    assert.equal(colourAt(buffer, 3, 1)[3], 0);
  });

  it('is a step Claude can take', () => {
    const buffer = makeBuffer(4, 4);
    paint(buffer, 1, 1, RED);

    assert.deepEqual(colourAt(drawSteps(buffer, [{ do: 'move', area: [0, 0, 3, 3], by: [1, 2] }]), 2, 3), RED);
    assert.throws(() => drawSteps(buffer, [{ do: 'move', area: [0, 0, 3, 3] }]), /"by" needs 2 whole numbers/);
  });
});
