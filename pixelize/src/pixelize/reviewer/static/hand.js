import { checkPixels } from '/js/studio/guard.js';
import { track } from '/js/studio/rounds.js';
import { remember, touched } from '/js/changes.js';
import { pngUrl } from '/js/decode.js';
import { copyBuffer } from '/js/pixels.js';
import { partOf } from '/js/select/part.js';
import { state } from '/js/store.js';
import { changesBetween, patch } from '/js/work/before.js';
import { askClaude } from './jobs.js';
import { startLive } from './live.js';
import { sizeOf } from './records.js';
import { areasOf, drawIn } from './within.js';

// One Claude that fixes one group of places. Several can work on a picture at once, so each has a copy
// of its own: it sees only its own changes, and only those go into the picture.

export const MOST_CENTS = 100;
const LIMIT = `Stopped at the limit of about ${MOST_CENTS} cents for one picture. What was drawn so far stays.`;

// Claude gets only the reviewed part, so it can never draw on the frame beside it. All that is drawn is
// one undo step, unless the person drew in between: then their step must not be lost.
export function putIn(run, before, after) {
  const { doc, area } = run;
  if (changesBetween(before, after).count === 0) {
    return;
  }

  const pixels = copyBuffer(doc.pixels);
  patch(pixels, { before, after, at: area });
  checkPixels(doc, pixels);
  track(doc, pixels, 'Claude reviewer');
  if (doc.version !== run.version) {
    remember(doc);
  }

  doc.pixels = pixels;
  touched(doc);
  run.version = doc.version;
}

const isThere = ({ doc, size }) => state.docs.includes(doc) && sizeOf(doc) === size;

function checkIsThere({ doc, size }) {
  if (!state.docs.includes(doc)) {
    throw new Error('The picture was closed.');
  }

  if (sizeOf(doc) !== size) {
    throw new Error('The picture changed its size while Claude fixed it. Review it again.');
  }
}

// `spent` is what all that work on this picture have cost so far.
function askNext(run, asked, onPart) {
  if (run.spent() >= MOST_CENTS) {
    throw new Error(LIMIT);
  }

  return askClaude('fix', { body: JSON.stringify(asked), signal: run.signal, onPart });
}

// A wrong step draws nothing at all, and Claude hears why.
function drawnBy(own, steps, draw) {
  try {
    return { drawn: draw(own, steps), error: '' };
  } catch (wrong) {
    return { drawn: own, error: wrong.message };
  }
}

// A drawing that is cut off half way is worse than none, so it goes back to the last whole one.
async function takeTurn(run, own, { asked, onPart, draw }) {
  const put = (before, after) => {
    checkIsThere(run);
    putIn(run, before, after);
  };
  const live = startLive(own, { put, draw });
  try {
    const turn = await askNext(run, { ...asked, png: pngUrl(own) }, (part) => {
      live.draw(part.steps ?? []);
      onPart(part);
    });
    const { drawn, error } = drawnBy(own, turn.steps ?? [], draw);
    await live.end(drawn);
    checkIsThere(run);
    run.signal.throwIfAborted();

    return { turn, drawn, error };
  } catch (wrong) {
    if (isThere(run)) {
      live.putBack();
    }

    throw wrong;
  }
}

export async function fixGroup(run, places, { onPart, onTurn }) {
  const areas = areasOf(places);
  const draw = (buffer, steps) => drawIn(buffer, steps, areas);
  let own = partOf(run.doc.pixels, run.area);
  let asked = { places, keep: run.keep, what: run.what };
  for (;;) {
    const { turn, drawn, error } = await takeTurn(run, own, { asked, onPart, draw });
    if (turn.done) {
      return turn;
    }

    onTurn(turn);
    own = drawn;
    asked = { number: turn.number, error };
  }
}
