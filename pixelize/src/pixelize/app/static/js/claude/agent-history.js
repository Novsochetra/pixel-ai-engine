import { checkPixels } from '../studio/guard.js';
import { track } from '../studio/rounds.js';
import { copyBuffer } from '../pixels.js';

const MAX_STEPS = 60;
const MAX_PIXELS = 1_000_000;
const words = ({ width, height, data }) => new Uint32Array(data.buffer, data.byteOffset, width * height);

export function recordAgent(doc, agent, before, after) {
  if (!agent || before.width !== after.width || before.height !== after.height) {
    return;
  }

  const [from, to] = [words(before), words(after)];
  const changes = [];
  for (let i = 0; i < from.length; i += 1) {
    if (from[i] !== to[i]) {
      if (changes.length === MAX_PIXELS) {
        changes.length = 0;
        changes.tooLarge = true;
        break;
      }

      changes.push([i, from[i], to[i]]);
    }
  }

  if (!changes.length && !changes.tooLarge) {
    return;
  }

  doc.agentHistory ??= new Map();
  const history = doc.agentHistory.get(agent) ?? { past: [], future: [] };
  history.past.push({ width: before.width, height: before.height, changes, tooLarge: Boolean(changes.tooLarge) });
  history.future = [];
  while (history.past.length > MAX_STEPS || history.past.reduce((n, step) => n + step.changes.length, 0) > MAX_PIXELS) {
    history.past.shift();
  }

  doc.agentHistory.set(agent, history);
}

export function stepAgent(doc, agent, redo) {
  const history = doc.agentHistory?.get(agent);
  const source = redo ? history?.future : history?.past;
  const destination = redo ? history?.past : history?.future;
  const step = source?.at(-1);
  if (!step) {
    throw new Error('There is no saved drawing pass for this agent.');
  }

  if (step.tooLarge) {
    throw new Error('This drawing pass exceeds the agent undo limit. Use the editor history if appropriate.');
  }

  if (step.width !== doc.pixels.width || step.height !== doc.pixels.height) {
    throw new Error('The picture size changed. This drawing pass cannot be restored.');
  }

  const pixels = copyBuffer(doc.pixels);
  const into = words(pixels);
  const applied = [];
  for (const change of step.changes) {
    const [index, before, after] = change;
    if (into[index] === (redo ? before : after)) {
      into[index] = redo ? after : before;
      applied.push(change);
    }
  }

  checkPixels(doc, pixels);
  track(doc, pixels, agent);
  source.pop();
  if (applied.length) {
    destination.push({ ...step, changes: applied });
  }

  return { pixels, applied: applied.length, skipped: step.changes.length - applied.length };
}
