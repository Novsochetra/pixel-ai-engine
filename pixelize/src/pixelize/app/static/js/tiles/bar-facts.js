import { isRoomStep, isStepDone, showsRoom, shownStep, STEPS } from './facts.js';

// What the bar says, worked out from the set and from what the page shows.

const BUILDING = ['block', 'bare-block', 'ground', 'bare', 'hole', 'water', 'air', 'decor'];

export const isBuilding = (tool) => BUILDING.includes(tool);

// What is still wrong in one step: a fault in a cut piece goes on into every tile.
export function wrongIn(set, step) {
  const isHere = (spot) => spot.step === step;

  return set.marks.filter(isHere).length + set.notes.filter((note) => !note.is_done && isHere(note)).length;
}

export const VIEWS = STEPS.filter(([name]) => name !== 'marks');

const SHORT = { pieces: 'Cut', pixels: 'Pixels', room: 'Room' };
export const shortTitle = ([name, title]) => SHORT[name] ?? title;

export const isShown = (set, picked, name) => {
  const shown = shownStep(set, picked);

  return shown === name || (name === 'room' && isRoomStep(shown));
};

function nextView(set, picked) {
  const at = VIEWS.findIndex(([name]) => name === shownStep(set, picked));

  return VIEWS[at + 1];
}

// The one main button: what most helps this set go on.
export function mainAct(set, picked) {
  if (set.state === 'stuck') {
    return { act: 'about', title: 'Fix the settings', hint: 'See what is wrong and make the tiles again' };
  }

  if (!showsRoom(set, picked)) {
    const view = nextView(set, picked);
    const [name] = view;

    return isStepDone(set, name)
      ? { act: 'next', step: name, title: `Next: ${shortTitle(view)}`, hint: 'Go on to the next step' }
      : { act: '', title: 'Making it…', hint: 'The next step is being made' };
  }

  if (set.state === 'making') {
    return { act: '', title: 'Making it…', hint: 'The tiles are being made' };
  }

  return set.yes_at
    ? { act: 'export', title: 'Export files', hint: 'Save the tiles as files for the game' }
    : { act: 'yes', title: 'Yes, use these', hint: 'Say yes to these tiles. New tiles need a new yes' };
}

const LOOKS = {
  paintings: 'Is each painting whole, with pink all round it?',
  pieces: 'Is each stone whole, with its dark outline?',
  pixels: 'Are all pixels there, clean and in the right colour?',
  tiles: 'Does each tile end clean?',
};

// One line over the picture: how the chosen tool works, or what to look for in this step.
export function hintOf(set, { step, tool }) {
  if (set.state === 'stuck') {
    return set.problem;
  }

  if (tool === 'circle') {
    return 'Drag round a bad spot, then say what is wrong. Esc stops.';
  }

  if (!showsRoom(set, step)) {
    return LOOKS[shownStep(set, step)];
  }

  return isBuilding(tool) ? 'Pick a piece, then press or drag in the room. Esc stops.' : '';
}
