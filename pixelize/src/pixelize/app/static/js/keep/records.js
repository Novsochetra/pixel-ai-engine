import { isLive } from '../agents/facts.js';
import { createHistory } from '../history.js';
import { linkToPart } from '../scenes/linked.js';
import { linkTo } from '../tiles/linked.js';

const DAY = 24 * 60 * 60 * 1000;
const FORGET_AFTER = 30 * DAY;

export const keyOf = (windowId, doc) => `${windowId}:${doc.id}`;

const liveOf = (doc) => (isLive(doc) ? { agent: doc.live.agent, art: doc.live.art, id: doc.live.id, drawn: doc.live.drawn } : null);

const openedOf = ({ opened, version }) => (opened ? { by: opened.by, isSaved: opened.saved === version } : null);

const ofSetOf = ({ ofSet }) => (ofSet ? { set: ofSet.set, picture: ofSet.picture } : null);

const ofSceneOf = ({ ofScene }) => (ofScene ? { scene: ofScene.scene, picture: ofScene.picture } : null);

const cutOf = ({ sheet }) => (sheet ? { grid: sheet.grid, row: sheet.row } : null);

// What a kept picture depends on. The frame that shows is left out: it changes as the frames play.
export const signatureOf = (doc) => JSON.stringify([doc.version, doc.name, cutOf(doc), liveOf(doc), Boolean(doc.tiled), openedOf(doc), ofSetOf(doc), ofSceneOf(doc), doc.from ?? null, doc.frameTiming ?? null, doc.studioVersion ?? 0, doc.character]);

// The pixels stay raw, as a canvas makes a PNG with slightly other colours where they are half clear.
export function recordOf(windowId, doc) {
  const { id, name, file, pixels, info, tiled, from = null } = doc;

  const { locks, allowed, reference, rounds, character } = doc;
  return { locks, allowed, reference, rounds, character, key: keyOf(windowId, doc), window: windowId, id, name, file, pixels, info, tiled, cut: cutOf(doc), live: liveOf(doc), from, frameTiming: doc.frameTiming ?? null, opened: openedOf(doc), ofSet: ofSetOf(doc), ofScene: ofSceneOf(doc) };
}

// Undo steps are not kept: they can be 300 MB a picture.
export function docOf({ id, name, file, pixels, info, tiled = false, cut, live, from = null, opened = null, ofSet = null, ofScene = null, frameTiming = null, locks, allowed, reference, rounds, character }, original) {
  return {
    id,
    name,
    file,
    original,
    pixels,
    info,
    history: createHistory(),
    frameTiming, locks, allowed, reference, rounds, character: character && { ...character, seen: 0, settings: 0 },
    view: null,
    selection: null,
    tiled,
    sheet: cut && { ...cut, index: 0, strips: null, version: null },
    live: live && { ...live, version: 0, state: 'quiet', isLoading: false },
    from,
    isUsed: false,
    opened: opened && { by: opened.by, saved: opened.isSaved ? 0 : null },
    spot: null,
    before: null,
    ofSet: ofSet && linkTo(ofSet.set, ofSet.picture),
    ofScene: ofScene && linkToPart(ofScene.scene, ofScene.picture),
    layer: null,
    palette: null,
    version: 0,
  };
}

// Windows whose work can come back in a new one, the last used first, and those nobody came back for.
export function sortWindows(windows, now) {
  const isOld = ({ used }) => now - used > FORGET_AFTER;

  return {
    waiting: windows.filter((window) => !isOld(window)).sort((one, other) => other.used - one.used),
    old: windows.filter(isOld),
  };
}
