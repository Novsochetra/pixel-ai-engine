// What the Tiles page says about each set, worked out from what the server lists.

export const STEPS = [
  ['paintings', 'Paintings'],
  ['pieces', 'Cut pieces'],
  ['pixels', 'Pixel pieces'],
  ['tiles', 'Tiles'],
  ['room', 'Test room'],
  ['marks', 'Marks'],
];

export const KINDS = [
  ['stone', 'Cut stone'],
  ['earth', 'Earth or rock'],
];

const GAP = 12;
const FILES = ['kit', 'mat', 'fill', 'fringe'];
export const isRoomStep = (step) => step === 'room' || step === 'marks';

export const kindOf = (step) => (isRoomStep(step) ? 'room' : step);

export function picturesOf(set, step) {
  if (step === 'paintings') {
    return Object.keys(set.sources).map((name) => `painting-${name}`);
  }

  if (step === 'tiles') {
    return set.made.length ? set.made : FILES;
  }

  return isRoomStep(step) ? ['room'] : [step];
}

const placeOf = (name) => STEPS.findIndex(([step]) => step === name);

export const isStepDone = (set, name) => placeOf(name) < set.steps_done;

// The step picked by hand, or else the newest one, so the page goes along while a set is made.
export function shownStep(set, picked) {
  return picked && isStepDone(set, picked) ? picked : STEPS[Math.max(0, set.steps_done - 1)][0];
}

export function showsRoom(set, picked) {
  return isRoomStep(shownStep(set, picked));
}

// The pictures of a step one under the other.
export function stacked(images, names = []) {
  let y = 0;
  const placed = images.map((image, i) => {
    const spot = { image, x: 0, y, name: names[i] };
    y += image.height + GAP;

    return spot;
  });

  return { placed, width: Math.max(...images.map(({ width }) => width)), height: y - GAP };
}

export function stateOf(set) {
  if (set.state === 'stuck') {
    return ['stuck', set.problem];
  }

  if (set.state === 'making') {
    return ['working', `Step ${set.steps_done} of ${STEPS.length} is done`];
  }

  return set.yes_at ? ['done', 'You said yes'] : ['waiting', 'Waits for your yes'];
}

export const openNotes = (set) => set.notes.filter((note) => !note.is_done).length;

// The block under a room pixel: blocks are as wide as a tile and half as tall.
export function blockAt({ room, tile }, { x, y }) {
  const [column, row] = [Math.floor(x / tile), Math.floor((y * 2) / tile)];
  const isInside = row >= 0 && row < room.length && column >= 0 && column < room[0].length;

  return isInside ? { column, row } : null;
}

// Every block between two, so a quick drag leaves none out.
export function blocksBetween(from, to) {
  const steps = Math.max(Math.abs(to.column - from.column), Math.abs(to.row - from.row), 1);

  return Array.from({ length: steps + 1 }, (_, i) => ({
    column: Math.round(from.column + ((to.column - from.column) * i) / steps),
    row: Math.round(from.row + ((to.row - from.row) * i) / steps),
  }));
}

// One stroke for blocks that lie in a row, so a large brush does not send a hundred.
export function strokesOf(block, cells) {
  const strokes = [];
  for (const { column, row } of [...cells].sort((a, b) => a.row - b.row || a.column - b.column)) {
    const last = strokes.at(-1)?.area;
    if (last?.[1] === row && last[2] === column - 1) {
      last[2] = column;
    } else {
      strokes.push({ block, area: [column, row, column, row] });
    }
  }

  return strokes;
}

export function boxBetween(from, to) {
  return [Math.min(from.x, to.x), Math.min(from.y, to.y), Math.max(from.x, to.x), Math.max(from.y, to.y)].map(Math.round);
}
