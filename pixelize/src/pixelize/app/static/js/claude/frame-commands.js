import { checkStructure } from '../studio/guard.js';
import { remember, touched } from '../changes.js';
import { pngUrl } from '../decode.js';
import { copyBuffer } from '../pixels.js';
import { cellAt } from '../player/grid.js';
import { duplicateTiming, setDuration } from '../player/timing.js';
import { changed } from '../store.js';
import { noteDraw } from '../work/spot.js';
import { checkVersion, docOf } from './document.js';
import { applyDraw } from './drawing.js';
import { duplicateCell, frameGrid, partOf, putPart, showCell } from './frame-tools.js';
import { sendLinked } from './send-linked.js';
import { drawSteps } from './steps.js';
import { summary, withPixels } from './summary.js';

function targetFrame(doc, command) {
  const frame = frameGrid(doc.pixels, command);
  const grid = doc.sheet?.grid;
  if (doc.character && (command.rows !== 1 || command.columns !== doc.frameTiming.columns)) {
    throw new Error('Use the character animation grid.');
  }
  if (grid?.columns === frame.grid.columns && grid.rows === frame.grid.rows) frame.grid = grid;
  return frame;
}

export async function editFrame(command) {
  const doc = docOf(command);
  checkVersion(doc, command);

  const frame = targetFrame(doc, command);
  const rect = cellAt(doc.pixels, frame.grid, frame.column, frame.row);
  const part = drawSteps(partOf(doc.pixels, rect), command.steps);
  const drawn = copyBuffer(doc.pixels);
  putPart(drawn, part, rect);

  const answer = await applyDraw(doc, drawn, command.agent);
  showCell(doc, frame);
  changed();

  return answer;
}

export async function duplicateFrame(command) {
  const doc = docOf(command);
  checkVersion(doc, command);

  const frame = targetFrame(doc, command);
  if (doc.character) throw new Error('Character layers share a fixed frame count.');
  checkStructure(doc);
  const result = duplicateCell(doc.pixels, frame);
  const before = doc.pixels;
  remember(doc);
  duplicateTiming(doc, frame.grid, result.frame.grid, frame.column, frame.row);
  doc.pixels = result.pixels;
  touched(doc);
  showCell(doc, result.frame);
  noteDraw(doc, before, command.agent);
  await sendLinked(doc, command.agent);
  changed();

  return { ...withPixels(doc), before: pngUrl(before) };
}

export function frameDuration(command) {
  const doc = docOf(command);
  checkVersion(doc, command);

  const frame = targetFrame(doc, command);
  if (doc.rounds) {
    throw new Error('Finish reviewing pixel edits before changing timing.');
  }
  setDuration(doc, frame, command.ms);
  showCell(doc, frame);
  changed();

  return { ...summary(doc), ms: command.ms };
}
