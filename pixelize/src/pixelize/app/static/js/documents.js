import { pixelizeFile } from './api.js';
import { bufferFromUrl } from './decode.js';
import { remember, touched } from './changes.js';
import { createHistory } from './history.js';
import { isGrown } from './original.js';
import { foundGrid, openSheet } from './player/sheet.js';
import { state, update } from './store.js';

// The width of art that is finished already: no pixel of it is changed.
export const AS_IT_IS = 'same';

let nextId = 1;

const nameOf = (file) => file.name.replace(/\.[^.]+$/, '') || 'picture';

async function makeDoc(file) {
  return {
    id: nextId++,
    name: nameOf(file),
    file,
    original: await createImageBitmap(file),
    pixels: null,
    info: null,
    history: createHistory(),
    view: null,
    sheet: null,
    // The cut it had when its frames were closed.
    closed: null,
    selection: null,
    // Shown repeated, to see the seams of a tile.
    tiled: false,
    // Whose art it shows as it is drawn, for a tab opened from the Agents page.
    live: null,
    // That agent's name, which stays when the tab no longer follows it.
    from: null,
    // Something was done with it, such as a review, so another picture never takes its tab.
    isUsed: false,
    // The agent that opened it, with the version it last saved.
    opened: null,
    // Where an agent works in it now, and how it was before that work.
    spot: null,
    before: null,
    // The picture of a tile set it shows, whose pixels change with it.
    ofSet: null,
    // The picture of a scene it shows, likewise.
    ofScene: null,
    layer: null,
    palette: null,
    version: 0,
  };
}

// A picture kept from before comes back with its number, as an agent may still work on it.
export function putBack(doc) {
  nextId = Math.max(nextId, doc.id + 1);
  state.docs.push(doc);
}

export async function pixelsOf(file) {
  const url = URL.createObjectURL(file);
  try {
    return await bufferFromUrl(url);
  } finally {
    URL.revokeObjectURL(url);
  }
}

async function pixelsFor(file, settings) {
  if (settings.width === AS_IT_IS) {
    return { buffer: await pixelsOf(file), pixel: 1 };
  }

  const { png, pixel } = await pixelizeFile(file, settings);

  return { buffer: await bufferFromUrl(png), pixel };
}

export async function pixelizeDoc(doc, settings = state.settings) {
  if (doc.character) throw new Error('Character layers use their original grid.');
  if (doc.rounds || doc.locks?.length) {
    throw new Error('Finish the review and clear pixel locks before pixelizing again.');
  }
  if (doc.ofSet) {
    throw new Error(`${doc.name} is made by its tile set. Change the set on the Tiles page.`);
  }

  update({ busy: `Pixelizing ${doc.name}…` });
  try {
    const { buffer, pixel } = await pixelsFor(doc.file, settings);
    if (doc.pixels) {
      remember(doc);
    }

    const resized = !doc.pixels || doc.pixels.width !== buffer.width || doc.pixels.height !== buffer.height;
    // The file has none of the added frames, so their cut would go through its drawing.
    const lostFrames = Boolean(doc.sheet) && isGrown(doc);
    doc.pixels = buffer;
    if (lostFrames) {
      openSheet(doc, foundGrid(doc));
    }

    doc.info = { pixel, isAsItWas: settings.width === AS_IT_IS };
    doc.view = resized ? null : doc.view;
    touched(doc);
  } finally {
    update({ busy: '' });
  }
}

async function addDoc(file) {
  const doc = await makeDoc(file);
  state.docs.push(doc);
  update({ activeId: doc.id });

  return doc;
}

export async function openPicture(file, settings) {
  const doc = await addDoc(file);
  try {
    await pixelizeDoc(doc, settings);
  } catch (error) {
    closeDoc(doc.id);
    throw error;
  }

  return doc;
}

export async function openFiles(files, onError, settings) {
  for (const file of files) {
    try {
      await pixelizeDoc(await addDoc(file), settings);
    } catch (error) {
      onError(`${file.name}: ${error.message}`);
    }
  }
}

export async function pixelizeAll(onError) {
  for (const doc of state.docs.filter(({ ofSet, ofScene }) => !ofSet && !ofScene)) {
    await pixelizeDoc(doc).catch((error) => onError(`${doc.name}: ${error.message}`));
  }
}

export function closeDoc(id) {
  const index = state.docs.findIndex((doc) => doc.id === id);
  state.docs.splice(index, 1);
  const next = state.docs[Math.min(index, state.docs.length - 1)];
  update({ activeId: state.activeId === id ? (next?.id ?? null) : state.activeId });
}
