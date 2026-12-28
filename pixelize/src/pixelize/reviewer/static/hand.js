import { remember, touched } from '/js/changes.js';
import { drawSteps } from '/js/claude/steps.js';
import { pngUrl } from '/js/decode.js';
import { copyBuffer } from '/js/pixels.js';
import { partOf } from '/js/select/part.js';
import { state } from '/js/store.js';
import { changesBetween, patch } from '/js/work/before.js';
import { askClaude } from './jobs.js';
import { sizeOf } from './records.js';

// One Claude that fixes one group of places. Several can work on a picture at once, so each has a copy
// of its own: it sees only its own changes, and only those go into the picture.

export const MOST_CENTS = 100;
const LIMIT = `Stopped at the limit of about ${MOST_CENTS} cents for one picture. What was drawn so far stays.`;

// Claude gets only the reviewed part, so it can never draw on the frame beside it. All that is drawn is
// one undo step, unless the person drew in between: then their step must not be lost.
export function drawFix(run, own, steps) {
  const { doc, area } = run;
  const drawn = drawSteps(own, steps);
  if (changesBetween(own, drawn).count === 0) {
    return drawn;
  }

  if (doc.version !== run.version) {
    remember(doc);
  }

  const pixels = copyBuffer(doc.pixels);
  patch(pixels, { before: own, after: drawn, at: area });
  doc.pixels = pixels;
  touched(doc);
  run.version = doc.version;

  return drawn;
}

function checkIsThere({ doc, size }) {
  if (!state.docs.includes(doc)) {
    throw new Error('The picture was closed.');
  }

  if (sizeOf(doc) !== size) {
    throw new Error('The picture changed its size while Claude fixed it. Review it again.');
  }
}

const nextTurn = ({ signal }, own, asked) =>
  askClaude('fix', { body: JSON.stringify({ ...asked, png: pngUrl(own) }), signal });

// `spent` is what all that work on this picture have cost so far.
function askNext(run, own, asked) {
  if (run.spent() >= MOST_CENTS) {
    throw new Error(LIMIT);
  }

  return nextTurn(run, own, asked);
}

export async function fixGroup(run, places, onTurn) {
  let own = partOf(run.doc.pixels, run.area);
  let turn = await askNext(run, own, { places, keep: run.keep, what: run.what });
  while (!turn.done) {
    checkIsThere(run);
    let error = '';
    try {
      own = drawFix(run, own, turn.steps);
    } catch (wrong) {
      error = wrong.message;
    }

    onTurn(turn);

    turn = await askNext(run, own, { number: turn.number, error });
  }

  return turn;
}
