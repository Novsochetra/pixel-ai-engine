import { touched } from '../changes.js';
import { AS_IT_IS, openPicture } from '../documents.js';
import { copyBuffer } from '../pixels.js';
import { onChange, state, update } from '../store.js';
import { hasUnsent, isShownBy, linkTo, titleOf } from './linked.js';
import { model, onTilesChange } from './model.js';
import { pictureAddress } from './requests.js';
import { coloursOf, fetchInTurn, isNewer, letGo, sendInTurn } from './syncing.js';

// Tile pictures in the editor, where the user and agents draw on the same tiles at the same time.

const setOf = (doc) => model.sets.find(({ number }) => number === doc.ofSet?.set);

let isWaiting = false;

// After what drew has run to its end: an agent's stroke is then sent in its own name.
function sendSoon() {
  if (isWaiting || state.isDrawing || !state.docs.some(hasUnsent)) {
    return;
  }

  isWaiting = true;
  setTimeout(() => {
    isWaiting = false;
    state.docs.filter(hasUnsent).forEach(sendInTurn);
  });
}

function follow() {
  for (const doc of state.docs.filter(({ ofSet }) => ofSet)) {
    const set = setOf(doc);
    if (!set && model.isLoaded) {
      letGo(doc, 'its tile set is gone.');
    } else if (set?.state === 'ready' && isNewer(set, doc.ofSet)) {
      fetchInTurn(doc, set);
    }
  }
}

// A tab kept from before a reload can come back later than the first news of its set.
function followKeptOnes() {
  if (state.docs.some(({ ofSet }) => ofSet && !ofSet.work && !ofSet.base)) {
    follow();
  }
}

export async function openTile(set, picture, isBehind = false) {
  const open = state.docs.find((doc) => isShownBy(doc, set, picture));
  const before = state.activeId;
  if (open) {
    update({ activeId: isBehind ? before : open.id });

    return open;
  }

  const colours = await coloursOf(set);
  const blob = await (await fetch(pictureAddress(set, picture))).blob();
  const file = new File([blob], `${set.name}, ${titleOf(set, picture)}.png`, { type: 'image/png' });
  const doc = await openPicture(file, { ...state.settings, width: AS_IT_IS });
  const link = linkTo(set.number, picture);
  doc.ofSet = { ...link, edition: set.edition, drawn: set.drawn, base: copyBuffer(doc.pixels), colours };
  touched(doc);
  doc.ofSet.version = doc.version;
  update({ activeId: isBehind && before ? before : doc.id });

  return doc;
}

export const isPolishing = () => state.docs.some(({ ofSet }) => ofSet);

export function followTiles() {
  onChange(sendSoon);
  onChange(followKeptOnes);
  onTilesChange(follow);
}
