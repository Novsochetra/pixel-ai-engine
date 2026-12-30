import { remember, touched } from '../changes.js';
import { copyBuffer } from '../pixels.js';
import { startBefore } from '../work/before.js';

const words = ({ data }) => new Uint32Array(data.buffer, data.byteOffset, data.length / 4);

export function nextRound(doc, note = '') {
  if (doc.rounds && doc.rounds[0].width !== doc.pixels.width || doc.rounds && doc.rounds[0].height !== doc.pixels.height) {
    throw new Error('Undo the resize before starting another pass.');
  }
  doc.rounds ??= [];
  doc.rounds.push({ note, changes: new Map(), agents: new Set(), width: doc.pixels.width, height: doc.pixels.height });
  startBefore(doc);
}

export function track(doc, next, agent) {
  const round = doc.rounds?.at(-1);
  if (!round) {
    return;
  }

  const from = words(doc.pixels);
  const to = words(next);
  if (next.width !== round.width || next.height !== round.height) {
    throw new Error('Finish the review before changing picture size.');
  }

  let count = round.changes.size;
  for (let i = 0; i < to.length; i += 1) {
    if (from[i] !== to[i] && !round.changes.has(i) && ++count > 500000) {
      throw new Error('Review limit reached. Ask the artist to finish this round.');
    }
  }

  for (let i = 0; i < to.length; i += 1) {
    if (from[i] !== to[i]) {
      const prior = round.changes.get(i);
      const base = prior?.after === from[i] ? prior.before : from[i];
      round.changes.set(i, { before: base, after: to[i] });
      round.agents.add(agent);
    }
  }
}

export function withoutRounds(doc, count) {
  const pixels = copyBuffer(doc.pixels);
  const into = words(pixels);
  const skipped = new Set();
  for (const round of doc.rounds.slice(-count).reverse()) {
    if (pixels.width !== round.width || pixels.height !== round.height) {
      throw new Error('The picture was resized. Undo the resize before rejecting changes.');
    }

    for (const [index, { before, after }] of round.changes) {
      if (into[index] !== after) {
        skipped.add(index);
      } else if (!skipped.has(index)) {
        into[index] = before;
      }
    }
  }

  return { pixels, skipped: skipped.size };
}

export function decide(doc, decision) {
  const count = decision === 'last' ? 1 : doc.rounds.length;
  const result = decision === 'accept' ? null : withoutRounds(doc, count);
  if (result) {
    remember(doc);
    doc.pixels = result.pixels;
  }

  doc.rounds.splice(-count);
  if (!doc.rounds.length) {
    doc.rounds = null;
  }

  if (result) doc.agentHistory?.clear();
  doc.before = null;
  if (doc.rounds) {
    startBefore(doc, withoutRounds(doc, 1).pixels);
  }

  touched(doc);

  return result?.skipped ?? 0;
}
