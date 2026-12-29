import { brushed, brushOf } from './brushes.js';
import { decorSpot, placedAt } from './decor-facts.js';
import { blockAt, blocksBetween, strokesOf } from './facts.js';
import { model } from './model.js';
import { askTiles } from './requests.js';
import { drawStage } from './stage.js';

// Blocks and decor go from the pointer to the server, and come back in the next picture of the room.

const keyOf = ({ column, row }) => `${column} ${row}`;

export function paintTo(set, gesture, point) {
  const block = blockAt(set, point);
  if (!block) {
    return;
  }

  const brush = brushOf(model.tool);
  const have = new Set(model.painted.map(keyOf));
  for (const cell of blocksBetween(gesture.last ?? block, block).flatMap((middle) => brushed(brush, set, middle))) {
    if (!have.has(keyOf(cell))) {
      have.add(keyOf(cell));
      model.painted.push({ ...cell, block: brush.block });
    }
  }

  gesture.last = block;
  drawStage();
}

export async function sendPainted(set) {
  const cells = model.painted;
  if (!(await askTiles('room', { set: set.number, strokes: cells.length ? strokesOf(cells[0].block, cells) : [] }))) {
    model.painted = [];
    drawStage();
  }
}

export const layDecor = (set, point) => askTiles('decor', { set: set.number, add: decorSpot(set, model.piece, point) });

export function liftDecor(set, point) {
  const item = placedAt(set, point);

  return item ? askTiles('decor', { set: set.number, remove: item.number }) : null;
}
