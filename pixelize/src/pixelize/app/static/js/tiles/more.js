import { refreshSets } from '../colour-sets.js';
import { showsRoom } from './facts.js';
import { chosenSet, model, tilesChanged } from './model.js';
import { askTiles, exportFiles } from './requests.js';
import { showWhole } from './stage.js';

// What one needs now and then: it stays out of the bar.

function askFirst(words, action, body) {
  if (window.confirm(words)) {
    askTiles(action, body);
  }
}

function roomEntries(set) {
  const { number } = set;
  const asGame = {
    title: 'Show as the game does now',
    isOn: set.as_game,
    run: () => askTiles('room', { set: number, as_game: !set.as_game }),
  };

  return [
    ...(set.made.some((name) => name === 'cover' || name === 'corner') ? [asGame] : []),
    { title: 'Take all decor away', isOff: !set.placed.length,
      run: () => askFirst('Take all decor out of the room? This cannot be undone.', 'decor', { set: number, clear: true }) },
    { title: 'Bring the first room back',
      run: () => askFirst('Bring the first room back? The blocks you laid go away. This cannot be undone.', 'room', { set: number, reset: true }) },
    null,
  ];
}

// The form lists the colour sets, and an agent may have made one since.
export async function openSettings() {
  await refreshSets().catch(() => {});
  tilesChanged({ drawer: 'about' });
}

export function moreEntries() {
  const set = chosenSet();

  return [
    { title: 'Fit the view', note: '0', run: showWhole },
    ...(showsRoom(set, model.step) ? roomEntries(set) : [null]),
    { title: 'Settings and paintings', run: openSettings },
    { title: 'Export files', isOff: set.state !== 'ready', run: () => exportFiles() },
    ...(set.yes_at ? [{ title: 'Take your yes back', run: () => askTiles('yes', { set: set.number, yes: false, drawn: set.drawn }) }] : []),
  ];
}
