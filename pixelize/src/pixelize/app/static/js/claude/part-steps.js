import { makeBuffer, moveArea } from '../pixels.js';
import { flipped, overlapOf, partOf, putPart, wholeOf } from '../select/part.js';
import { oneOf, whole } from './checks.js';

// The steps that take a part of the picture as it is: the agent's Select tool.

const DIRECTIONS = ['horizontal', 'vertical'];

function areaIn(buffer, area) {
  const [left, top, right, bottom] = whole(area, 4, 'area');
  const kept = overlapOf({ x: left, y: top, width: right - left + 1, height: bottom - top + 1 }, wholeOf(buffer));
  if (!kept) {
    throw new Error(`"area" holds nothing of the picture of ${buffer.width}x${buffer.height}`);
  }

  return kept;
}

// An area can hang over the edge. Its part then keeps its place in the whole area, turned round too.
function placeIn([left, top, right, bottom], kept, flip) {
  return {
    x: flip === 'horizontal' ? right - (kept.x + kept.width - 1) : kept.x - left,
    y: flip === 'vertical' ? bottom - (kept.y + kept.height - 1) : kept.y - top,
  };
}

export function move(buffer, { area, by }) {
  moveArea(buffer, areaIn(buffer, area), ...whole(by, 2, 'by'));
}

export function copy(buffer, { area, at, flip }) {
  const kept = areaIn(buffer, area);
  const [x, y] = whole(at, 2, 'at');
  const part = partOf(buffer, kept);
  const shown = flip === undefined ? part : flipped(part, oneOf(flip, DIRECTIONS, 'flip'));
  const place = placeIn(area, kept, flip);
  putPart(buffer, shown, { at: { x: x + place.x, y: y + place.y }, bounds: wholeOf(buffer), isSeeThrough: true });
}

export function flip(buffer, { area, flip: direction }) {
  const kept = areaIn(buffer, area);
  const part = flipped(partOf(buffer, kept), oneOf(direction, DIRECTIONS, 'flip'));
  const place = placeIn(area, kept, direction);
  putPart(buffer, makeBuffer(kept.width, kept.height), { at: kept, bounds: kept, isSeeThrough: false });
  putPart(buffer, part, { at: { x: area[0] + place.x, y: area[1] + place.y }, bounds: wholeOf(buffer), isSeeThrough: false });
}
