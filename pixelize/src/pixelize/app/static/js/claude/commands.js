import { checkStructure } from '../studio/guard.js';
import { pngUrl } from '../decode.js';
import { stepDoc } from '../changes.js';
import { closeDoc, openPicture } from '../documents.js';
import { pause } from '../player/playback.js';
import { chooseRow, openSheet, stripsIn } from '../player/sheet.js';
import { rectOf } from '../select/part.js';
import { changed, state, update } from '../store.js';
import { showToast } from '../toast.js';
import { endSpot, nameOf, noteDraw, showSpot } from '../work/spot.js';
import { checkCanClose, openedBy } from './closing.js';
import { checkVersion, docOf } from './document.js';
import { draw, undoAgent } from './drawing.js';
import { duplicateFrame, editFrame, frameDuration } from './frame-commands.js';
import { sendLinked } from './send-linked.js';
import { summary, withPixels } from './summary.js';

// The optional reviewer imports the lookup alongside COMMANDS.
export { docOf };

async function open({ name, url, settings, agent }) {
  const blob = await (await fetch(url)).blob();
  const doc = await openPicture(new File([blob], name, { type: blob.type }), { ...state.settings, ...settings });
  doc.opened = openedBy(doc, agent);
  showToast(`${nameOf(agent)} opened ${doc.name}`);

  return withPixels(doc);
}

// An older MCP says neither who looks nor where.
function focus(command) {
  const doc = docOf(command);
  pause();
  update({ activeId: doc.id });

  return withPixels(doc);
}

function read(command) {
  const doc = docOf(command);
  if (command.does) {
    showSpot(doc, { who: nameOf(command.agent), does: command.does, area: command.area ? rectOf(command.area) : null });
  }

  return withPixels(doc);
}

const step = (move) => async (command) => {
  const doc = docOf(command);
  const before = doc.pixels;
  checkVersion(doc, command);
  if (doc.character?.locked || doc.character?.silhouette) throw new Error('Character layer locked by the artist.');
  checkStructure(doc);
  if (!stepDoc(doc, move)) {
    throw new Error(`There is nothing to ${move}.`);
  }

  noteDraw(doc, before, command.agent);
  await sendLinked(doc, command.agent);
  showToast(`${nameOf(command.agent)} pressed ${move} on ${doc.name}`);

  return { ...withPixels(doc), before: pngUrl(before) };
};

// The window shows the same frames, so the user can play what the agent looks at.
function frames(command) {
  const doc = docOf(command);
  const { columns, rows, row } = command;
  if (doc.character && columns && (rows !== 1 || columns !== doc.frameTiming.columns)) {
    throw new Error('Use the character animation grid.');
  }
  if (columns && rows) {
    openSheet(doc, { columns, rows });
  } else if (!doc.sheet) {
    openSheet(doc);
  }

  const strips = stripsIn(doc).map(({ row, frames: cells }) => ({ row, frames: cells.map(({ x, y, width, height }) => [x, y, width, height]) }));
  if (strips.some((strip) => strip.row === row - 1)) {
    chooseRow(doc, row - 1);
  }

  const { grid } = doc.sheet;
  changed();

  return { ...withPixels(doc), ...grid, strips };
}

// The version is the one that was read for the file, as the user may have drawn on it since.
function saved(command) {
  const doc = docOf(command);
  if (doc.opened) {
    doc.opened.saved = command.version;
  }

  if (doc.before) {
    doc.before.isOver = true;
  }

  endSpot(doc, nameOf(command.agent));
  changed();

  return { picture: doc.id, name: doc.name };
}

function close(command) {
  const doc = docOf(command);
  if (doc.rounds) {
    throw new Error('The artist has a review open.');
  }

  checkCanClose(doc, command.agent);
  closeDoc(doc.id);
  showToast(`${nameOf(command.agent)} closed ${doc.name}`);

  return { picture: doc.id, name: doc.name };
}

// The reviewer, which can be left out, the tiles and the scenes add their own.
export const COMMANDS = {
  list: () => ({ pictures: state.docs.filter((doc) => doc.pixels).map(summary) }),
  open,
  focus,
  read,
  draw,
  editFrame,
  duplicateFrame,
  frameDuration,
  frames,
  undo: step('undo'),
  redo: step('redo'),
  undoAgent,
  saved,
  close,
};

export async function runCommand(command) {
  if (!Object.hasOwn(COMMANDS, command.do)) {
    throw new Error('This Pixelize window is older than the MCP. Reload it.');
  }

  return COMMANDS[command.do](command);
}
