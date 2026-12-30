import { checkPixels } from '../studio/guard.js';
import { track } from '../studio/rounds.js';
import { remember, touched } from '../changes.js';
import { pngUrl } from '../decode.js';
import { showToast } from '../toast.js';
import { reveal } from '../work/reveal.js';
import { nameOf, noteDraw } from '../work/spot.js';
import { recordAgent, stepAgent } from './agent-history.js';
import { checkVersion, docOf } from './document.js';
import { sendLinked } from './send-linked.js';
import { drawSteps } from './steps.js';
import { withPixels } from './summary.js';

export async function applyDraw(doc, drawn, agent) {
  const before = doc.pixels;
  if (drawn.data.some((value, i) => value !== before.data[i])) {
    checkPixels(doc, drawn);
    track(doc, drawn, agent);
    remember(doc);
    recordAgent(doc, agent, before, drawn);
    doc.pixels = drawn;
    touched(doc);
    noteDraw(doc, before, agent);
    reveal(doc, before);
    await sendLinked(doc, agent);
    showToast(`${nameOf(agent)} changed ${doc.name}`);
  }

  return { ...withPixels(doc), before: pngUrl(before) };
}

export async function draw(command) {
  const doc = docOf(command);
  checkVersion(doc, command);

  return applyDraw(doc, drawSteps(doc.pixels, command.steps), command.agent);
}

export async function undoAgent(command) {
  const doc = docOf(command);
  checkVersion(doc, command);
  const before = doc.pixels;
  const result = stepAgent(doc, command.agent, command.redo);
  if (result.applied) {
    remember(doc);
    doc.pixels = result.pixels;
    touched(doc);
    noteDraw(doc, before, command.agent);
    await sendLinked(doc, command.agent);
  }

  return { ...withPixels(doc), before: pngUrl(before), skipped: result.skipped };
}
