// Where a decor piece goes, and which one lies under a point: all in room pixels.

const SOLID = '#=';
// How far a piece looks for ground to stand on, in blocks, and how deep its foot stands in it, in pixels.
const NEAR = 2;
const FOOT = 2;

const isGround = (room, column, row) => SOLID.includes(room[row]?.[column] ?? '.');

// The ground line nearest to a row, or null where a piece would hang in the air.
function groundNear(room, column, row) {
  const near = Array.from({ length: 2 * NEAR + 1 }, (_, i) => row - NEAR + i).sort((a, b) => Math.abs(a - row) - Math.abs(b - row));

  return near.find((at) => isGround(room, column, at) && !isGround(room, column, at - 1)) ?? null;
}

const sizeOf = ([left, top, right, bottom]) => ({ width: right - left, height: bottom - top });

// A piece stands with its foot on ground that is near, or else hangs where the pointer is.
export function decorSpot({ room, tile, decor }, piece, point) {
  const { width, height } = sizeOf(decor[piece - 1]);
  const row = groundNear(room, Math.floor(point.x / tile), Math.round((point.y * 2) / tile));
  const foot = row === null ? point.y + height / 2 : (row * tile) / 2 + (FOOT * tile) / 16;

  return { piece, x: Math.max(0, Math.round(point.x - width / 2)), y: Math.max(0, Math.round(foot - height)) };
}

export function placedAt({ placed, decor }, { x, y }) {
  return placed.findLast((item) => {
    const { width, height } = sizeOf(decor[item.piece - 1] ?? [0, 0, 0, 0]);

    return x >= item.x && x < item.x + width && y >= item.y && y < item.y + height;
  });
}
