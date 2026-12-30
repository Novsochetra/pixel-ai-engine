import { pngBlob } from '../decode.js';
import { AS_IT_IS, openPicture } from '../documents.js';
import { pause } from '../player/playback.js';
import { openSheet, showFrame } from '../player/sheet.js';
import { activeDoc, changed, state, update } from '../store.js';
import { buffer, locate } from './model.js';
import { actors, notify, persist } from './storage.js';

const pending = new Map();
export const linked = (part) => state.docs.find((doc) => doc.character?.part === part.id);

export function configure(doc, ctx) {
  const { actor, animation, track, part } = ctx;
  doc.character = { part: part.id, revision: part.revision, locked: part.locked, silhouette: part.silhouette };
  doc.locks = structuredClone(part.locks);
  doc.allowed = part.allowed;
  doc.reference = actor.reference;
  const grid = { columns: animation.count, rows: 1, keepEmpty: true, once: !track.loop };
  doc.frameTiming = { ...grid, values: Object.fromEntries(track.frames.map((f, i) => [`0:${i}`, f.ms])) };
  if (doc.sheet) doc.sheet.grid = grid;
  doc.studioVersion = (doc.studioVersion ?? 0) + 1;
  mark(doc);
}

function mark(doc) {
  doc.character.seen = doc.version;
  doc.character.settings = doc.studioVersion ?? 0;
}

async function build(ctx) {
  const { actor, animation, track, part } = ctx;
  const name = [actor.name, animation.name, track.direction, part.name].join(' - ');
  const file = new File([await pngBlob(buffer(ctx))], name + '.png', { type: 'image/png' });
  const doc = await openPicture(file, { ...state.settings, width: AS_IT_IS });
  doc.pixels = buffer(ctx);
  doc.layer = doc.palette = null;
  doc.isUsed = true;
  configure(doc, ctx);
  openSheet(doc, { columns: animation.count, rows: 1, keepEmpty: true, once: !track.loop });
  return doc;
}

export async function connect(ctx, index = 0) {
  const { part, animation } = ctx;
  pause();
  if (!linked(part) && !pending.has(part)) pending.set(part, build(ctx).finally(() => pending.delete(part)));
  const doc = linked(part) ?? await pending.get(part);
  if (doc.character.revision !== part.revision) throw new Error('Stale layer tab. Save its pixels and close it before reopening.');
  if (!doc.sheet || doc.sheet.grid.columns !== animation.count || doc.sheet.grid.rows !== 1) {
    openSheet(doc, { columns: animation.count, rows: 1, keepEmpty: true, once: !ctx.track.loop });
  }
  showFrame(doc, index);
  update({ activeId: doc.id, mode: 'pixel', against: 'original' });
  return doc;
}

export function refreshLinks(ctx) {
  for (const part of ctx.track.layers) {
    const doc = linked(part);
    if (doc && doc.character.revision === part.revision) configure(doc, { ...ctx, part });
  }
  changed();
}

export function sync(redraw) {
  if (state.isDrawing) return;
  for (const doc of state.docs) {
    const link = doc.character;
    if (!link) continue;
    if (link.seen === undefined) {
      mark(doc);
      continue;
    }
    if (link.seen === doc.version && link.settings === (doc.studioVersion ?? 0)) continue;
    const ctx = locate(actors, link.part);
    if (!ctx) continue;
    const { actor, animation, track, part } = ctx;
    if (link.revision !== part.revision || doc.pixels.width !== actor.size * animation.count || doc.pixels.height !== actor.size) {
      notify('This layer has a conflicting edit. Save your editor tab separately.');
      continue;
    }
    mark(doc);
    part.pixels = structuredClone(doc.pixels);
    part.allowed = doc.allowed;
    part.locks = structuredClone(doc.locks ?? []);
    if (doc.reference?.url !== actor.reference?.url) {
      actor.reference = doc.reference;
      for (const tab of state.docs) {
        if (tab.character && locate(actors, tab.character.part)?.actor === actor) tab.reference = actor.reference;
      }
    }
    link.revision = ++part.revision;
    if (doc.frameTiming?.columns === animation.count) {
      track.frames.forEach((frame, i) => { frame.ms = doc.frameTiming.values['0:' + i] ?? Math.round(1000 / state.fps); });
      for (const other of track.layers) {
        const tab = linked(other);
        if (tab && tab !== doc) tab.frameTiming = structuredClone(doc.frameTiming);
      }
    }
    persist(actor);
    redraw(ctx, doc === activeDoc() ? doc.sheet?.index : undefined);
  }
}
