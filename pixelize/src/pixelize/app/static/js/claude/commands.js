import { pngUrl } from '../decode.js';
import { remember, stepDoc, touched } from '../changes.js';
import { closeDoc, openPicture } from '../documents.js';
import { chooseRow, openSheet, stripsIn } from '../player/sheet.js';
import { rectOf } from '../select/part.js';
import { changed, state } from '../store.js';
import { showToast } from '../toast.js';
import { endSpot, nameOf, noteDraw, showSpot } from '../work/spot.js';
import { checkCanClose, openedBy } from './closing.js';
import { sendLinked } from './send-linked.js';
import { drawSteps } from './steps.js';

const summary = (doc) => ({
  picture: doc.id,
  name: doc.name,
  width: doc.pixels.width,
  height: doc.pixels.height,
  version: doc.version,
  showing: doc.id === state.activeId,
  openedBy: doc.opened?.by ?? null,
});

export const withPixels = (doc) => ({ ...summary(doc), png: pngUrl(doc.pixels) });

export function docOf({ picture }) {
  const doc = state.docs.find(({ id, pixels }) => id === picture && pixels);
  if (!doc) {
    throw new Error(`No open picture has the number ${picture}. List the pictures to see their numbers.`);
  }

  return doc;
}

async function open({ name, url, settings, agent }) {
  const blob = await (await fetch(url)).blob();
  const doc = await openPicture(new File([blob], name, { type: blob.type }), { ...state.settings, ...settings });
  doc.opened = openedBy(doc, agent);
  showToast(`Claude opened ${doc.name}`);

  return withPixels(doc);
}

// An older MCP says neither who looks nor where.
function read(command) {
  const doc = docOf(command);
  if (command.does) {
    showSpot(doc, { who: nameOf(command.agent), does: command.does, area: command.area ? rectOf(command.area) : null });
  }

  return withPixels(doc);
}

async function draw(command) {
  const doc = docOf(command);
  const before = doc.pixels;
  const drawn = drawSteps(before, command.steps);
  if (drawn.data.some((value, i) => value !== before.data[i])) {
    remember(doc);
    doc.pixels = drawn;
    touched(doc);
    noteDraw(doc, before, command.agent);
    await sendLinked(doc, command.agent);
    showToast(`${nameOf(command.agent)} changed ${doc.name}`);
  }

  return { ...withPixels(doc), before: pngUrl(before) };
}

const step = (move) => async (command) => {
  const doc = docOf(command);
  const before = doc.pixels;
  if (!stepDoc(doc, move)) {
    throw new Error(`There is nothing to ${move}.`);
  }

  noteDraw(doc, before, command.agent);
  await sendLinked(doc, command.agent);
  showToast(`${nameOf(command.agent)} pressed ${move} on ${doc.name}`);

  return { ...withPixels(doc), before: pngUrl(before) };
};

// The window shows the same frames, so the user can play what Claude looks at.
function frames(command) {
  const doc = docOf(command);
  const { columns, rows, row } = command;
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

  endSpot(doc);
  changed();

  return { picture: doc.id, name: doc.name };
}

function close(command) {
  const doc = docOf(command);
  checkCanClose(doc, command.agent);
  closeDoc(doc.id);
  showToast(`Claude closed ${doc.name}`);

  return { picture: doc.id, name: doc.name };
}

// The reviewer, which can be left out, the tiles and the scenes add their own.
export const COMMANDS = {
  list: () => ({ pictures: state.docs.filter((doc) => doc.pixels).map(summary) }),
  open,
  read,
  draw,
  frames,
  undo: step('undo'),
  redo: step('redo'),
  saved,
  close,
};

export async function runCommand(command) {
  if (!Object.hasOwn(COMMANDS, command.do)) {
    throw new Error('This Pixelize window is older than the MCP. Reload it.');
  }

  return COMMANDS[command.do](command);
}
