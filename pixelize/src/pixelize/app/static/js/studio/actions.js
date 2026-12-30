import { openedBy } from '../claude/closing.js';
import { COMMANDS } from '../claude/commands.js';
import { docOf } from '../claude/document.js';
import { summary, withPixels } from '../claude/summary.js';
import { pngBlob } from '../decode.js';
import { AS_IT_IS, openPicture } from '../documents.js';
import { download } from '../dom.js';
import { pause, togglePlay } from '../player/playback.js';
import { framesOf, openSheet } from '../player/sheet.js';
import { shownDuration } from '../player/timing.js';
import { rectOf } from '../select/part.js';
import { changed, state } from '../store.js';
import { endSpot, nameOf, showSpot } from '../work/spot.js';
import { checks } from './checks.js';
import { design } from '../vfx/design.js';
import { library, resolveEffect, save, snapshot } from '../vfx/library.js';

export async function createEffect(options, source) {
  const { pixels, recipe } = source ? { pixels: source, recipe: options } : await resolveEffect(options);
  const file = new File([await pngBlob(pixels)], `VFX - ${options.name || options.effect}.png`, { type: 'image/png' });
  pause();
  const doc = await openPicture(file, { ...state.settings, width: AS_IT_IS });
  doc.isUsed = true;
  doc.opened = openedBy(doc, options.agent);
  const grid = { columns: recipe.count, rows: 1, keepEmpty: true, once: !recipe.loop, fps: recipe.fps ?? state.fps };
  openSheet(doc, grid);
  if (recipe.ms) {
    const values = Object.fromEntries(recipe.ms.map((ms, i) => [`0:${i}`, ms]));
    doc.frameTiming = { ...grid, values };
  }
  changed();
  if (state.activeId === doc.id && recipe.effect !== 'blank' && !state.playing) {
    togglePlay();
  }

  return doc;
}

function sequence(doc) {
  if (!doc.sheet) {
    throw new Error('Open Frames first and select the sequence to export.');
  }

  const frames = framesOf(doc).map((rect) => ({
    ...rect, ms: shownDuration(doc, rect) ?? Math.round(1000 / (doc.sheet.grid.fps ?? state.fps)),
  }));

  return { ...withPixels(doc), frames, loop: !doc.sheet.grid.once };
}

export async function exportLoop(doc, format) {
  const { frames, png, loop } = sequence(doc);
  const response = await fetch('/api/animation', {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ frames, png, format, loop }),
  });
  if (!response.ok) {
    throw new Error(response.status === 404 ? 'Restart Pixelize to enable animation export.' : (await response.json()).detail);
  }

  download(await response.blob(), doc.name.replace(/\.[^.]+$/, '') + '.' + format);
}

function cursor(command) {
  const doc = docOf(command);
  const who = nameOf(command.agent);
  if (command.area) {
    const area = rectOf(command.area);
    if (!command.area.every(Number.isInteger) || area.x < 0 || area.y < 0 || area.width < 1 || area.height < 1
        || area.x + area.width > doc.pixels.width || area.y + area.height > doc.pixels.height) {
      throw new Error('Choose an area inside the picture.');
    }
    showSpot(doc, { who, does: 'working', area });
  } else {
    endSpot(doc, who);
  }

  return summary(doc);
}

export function registerStudio() {
  COMMANDS.listVfx = () => ({ designs: library().map(({ png, ...recipe }) => recipe) });
  COMMANDS.saveVfx = (command) => ({
    name: save(command.name, command.picture !== undefined ? snapshot(docOf(command)) : design(command)),
  });
  COMMANDS.effect = async (command) => withPixels(await createEffect(command));
  COMMANDS.animation = (command) => sequence(docOf(command));
  COMMANDS.cursor = cursor;
  COMMANDS.inspectStudio = (command) => {
    const doc = docOf(command);
    return { ...summary(doc), checks: checks(doc), referenceUrl: doc.reference?.url };
  };
}
