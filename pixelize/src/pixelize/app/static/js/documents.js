import { pixelizeFile } from './api.js';
import { bufferFromUrl } from './decode.js';
import { createHistory } from './history.js';
import { activeDoc, changed, state, update } from './store.js';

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
    // Whose art it shows as it is drawn, for a tab opened from the Agents page.
    live: null,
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

// The pixels changed: what is drawn from them is made again when next needed.
export function touched(doc) {
  doc.layer = null;
  doc.palette = null;
  doc.version += 1;
  changed();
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
  update({ busy: `Pixelizing ${doc.name}…` });
  try {
    const { buffer, pixel } = await pixelsFor(doc.file, settings);
    if (doc.pixels) {
      doc.history.record(doc.pixels);
    }

    const resized = !doc.pixels || doc.pixels.width !== buffer.width || doc.pixels.height !== buffer.height;
    doc.pixels = buffer;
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
  for (const doc of state.docs) {
    await pixelizeDoc(doc).catch((error) => onError(`${doc.name}: ${error.message}`));
  }
}

export function closeDoc(id) {
  const index = state.docs.findIndex((doc) => doc.id === id);
  state.docs.splice(index, 1);
  const next = state.docs[Math.min(index, state.docs.length - 1)];
  update({ activeId: next?.id ?? null });
}

export function stepDoc(doc, move) {
  const restored = doc?.pixels && doc.history[move](doc.pixels);
  if (!restored) {
    return false;
  }

  const resized = restored.width !== doc.pixels.width || restored.height !== doc.pixels.height;
  doc.pixels = restored;
  doc.view = resized ? null : doc.view;
  touched(doc);

  return true;
}

export const undo = () => stepDoc(activeDoc(), 'undo');

export const redo = () => stepDoc(activeDoc(), 'redo');
