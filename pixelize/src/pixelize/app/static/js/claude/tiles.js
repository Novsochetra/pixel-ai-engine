import { state } from '../store.js';
import { isShownBy, picturesToPolish } from '../tiles/linked.js';
import { model } from '../tiles/model.js';
import { openTile } from '../tiles/polish.js';
import { openedBy } from './closing.js';
import { COMMANDS } from './commands.js';
import { withPixels } from './summary.js';

// A picture of a tile set, for an agent to change its pixels. It opens behind what the user looks at.
async function openTiles({ set: number, tile: picture, agent }) {
  const set = model.sets.find((each) => each.number === number);
  if (!set) {
    throw new Error(`This window has not heard of tile set ${number} yet. Try again in a moment.`);
  }

  if (!picturesToPolish(set).includes(picture)) {
    throw new Error(`Set ${number} has these pictures to change: ${picturesToPolish(set).join(', ')}.`);
  }

  const alreadyOpen = state.docs.some((doc) => isShownBy(doc, set, picture));
  const doc = await openTile(set, picture, true);
  if (!alreadyOpen) {
    doc.opened = openedBy(doc, agent);
  }

  return withPixels(doc);
}

export function addTileCommands() {
  COMMANDS.tiles = openTiles;
}
