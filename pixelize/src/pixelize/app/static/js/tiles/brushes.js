// What a press on the room lays: one block, or a whole one of three by three with its corners, edges and middle.

const ONE = { wide: 1, tall: 1 };
const WHOLE = { wide: 3, tall: 6 };

const BRUSHES = {
  ground: { block: 'ground', ...ONE },
  bare: { block: 'bare', ...ONE },
  air: { block: 'air', ...ONE },
  hole: { block: 'hole', ...ONE },
  water: { block: 'water', ...ONE },
  block: { block: 'ground', ...WHOLE },
  'bare-block': { block: 'bare', ...WHOLE },
};

export const brushOf = (tool) => BRUSHES[tool] ?? null;

// The blocks under the brush with the pressed one in its middle, as far as they lie in the room.
export function brushed({ wide, tall }, { room }, { column, row }) {
  const [left, top] = [column - Math.floor(wide / 2), row - Math.floor(tall / 2)];
  const cells = Array.from({ length: wide * tall }, (_, i) => ({ column: left + (i % wide), row: top + Math.floor(i / wide) }));

  return cells.filter((cell) => cell.row >= 0 && cell.row < room.length && cell.column >= 0 && cell.column < room[0].length);
}
