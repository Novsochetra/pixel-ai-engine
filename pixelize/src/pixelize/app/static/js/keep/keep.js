import { putBack } from '../documents.js';
import { onChange, state, update } from '../store.js';
import { showToast } from '../toast.js';
import { docOf, keyOf, recordOf, signatureOf, sortWindows } from './records.js';
import { docsIn, forgetWindow, openStorage, windowsIn, write } from './storage.js';
import { hold, takeWindowId } from './window-id.js';

// Keeps the open pictures in this browser, so a reload, a closed tab or a stopped server loses none.

const SAVE_AFTER = 500;

const kept = new Map();
let keptActive = null;
let failedBefore = false;

async function bringBack(database, windowId, activeId) {
  for (const record of await docsIn(database, windowId)) {
    const doc = docOf(record, await createImageBitmap(record.file));
    putBack(doc);
    kept.set(keyOf(windowId, doc), signatureOf(doc));
  }

  if (kept.size) {
    keptActive = activeId;
    update({ activeId: state.docs.some(({ id }) => id === activeId) ? activeId : state.docs[0].id });
    showToast(kept.size === 1 ? 'Your picture is back' : `Your ${kept.size} pictures are back`);
  }
}

function changesIn(windowId) {
  const docs = state.docs.filter(({ pixels }) => pixels);
  const open = new Set(state.docs.map((doc) => keyOf(windowId, doc)));

  return {
    changed: docs.filter((doc) => kept.get(keyOf(windowId, doc)) !== signatureOf(doc)),
    goneKeys: [...kept.keys()].filter((key) => !open.has(key)),
  };
}

async function save(database, windowId) {
  const { changed, goneKeys } = changesIn(windowId);
  if (!changed.length && !goneKeys.length && keptActive === state.activeId) {
    return;
  }

  // Marked before the write ends, as a change made meanwhile must be written again.
  keptActive = state.activeId;
  changed.forEach((doc) => kept.set(keyOf(windowId, doc), signatureOf(doc)));
  goneKeys.forEach((key) => kept.delete(key));

  try {
    // An empty window is not listed, or it would come back in place of one with work.
    const windowRecord = state.docs.length ? { id: windowId, activeId: state.activeId, used: Date.now() } : null;
    await write(database, { windowId, windowRecord, records: changed.map((doc) => recordOf(windowId, doc)), goneKeys });
    failedBefore = false;
  } catch (error) {
    changed.forEach((doc) => kept.delete(keyOf(windowId, doc)));
    throw error;
  }
}

function saveOnChange(database, windowId, onError) {
  let timer = 0;
  const saveNow = () => {
    clearTimeout(timer);
    timer = 0;
    save(database, windowId).catch((error) => {
      if (!failedBefore) {
        onError(`Your pictures are not saved, so export them: ${error?.message ?? 'the disk is full'}`);
      }

      failedBefore = true;
    });
  };

  // Frames that play change the state many times a second, so a save never waits for a quiet moment.
  onChange(() => (timer ||= setTimeout(saveNow, SAVE_AFTER)));
  document.addEventListener('visibilitychange', saveNow);
  window.addEventListener('pagehide', saveNow);
  saveNow();
}

// One that is still open, however long ago it changed, holds its name and stays.
async function forgetOld(database, old) {
  for (const { id } of old) {
    if (await hold(id, { ifAvailable: true })) {
      await forgetWindow(database, id);
    }
  }
}

export async function keepWork(onError) {
  try {
    const database = await openStorage();
    const windows = await windowsIn(database);
    const { waiting, old } = sortWindows(windows, Date.now());
    const windowId = await takeWindowId(windows.map(({ id }) => id), waiting.map(({ id }) => id));
    await bringBack(database, windowId, windows.find(({ id }) => id === windowId)?.activeId);
    saveOnChange(database, windowId, onError);
    await forgetOld(database, old);
  } catch (error) {
    onError(`This browser keeps no pictures, so export your work: ${error.message}`);
  }
}
