import { pixelizeFile } from './api.js';
import { bufferFromUrl } from './decode.js';
import { createHistory } from './history.js';
import { activeDoc, changed, state, update } from './store.js';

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
    layer: null,
    palette: null,
    version: 0,
  };
}

// The pixels changed: what is drawn from them is made again when next needed.
export function touched(doc) {
  doc.layer = null;
  doc.palette = null;
  doc.version += 1;
  changed();
}

export async function pixelizeDoc(doc) {
  update({ busy: `Pixelizing ${doc.name}…` });
  try {
    const result = await pixelizeFile(doc.file, state.settings);
    const buffer = await bufferFromUrl(result.png);
    if (doc.pixels) {
      doc.history.record(doc.pixels);
    }

    const resized = !doc.pixels || doc.pixels.width !== buffer.width || doc.pixels.height !== buffer.height;
    doc.pixels = buffer;
    doc.info = { pixel: result.pixel, colours: result.colours };
    doc.view = resized ? null : doc.view;
    touched(doc);
  } finally {
    update({ busy: '' });
  }
}

export async function openFiles(files, onError) {
  for (const file of files) {
    try {
      const doc = await makeDoc(file);
      state.docs.push(doc);
      update({ activeId: doc.id });
      await pixelizeDoc(doc);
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

function step(move) {
  const doc = activeDoc();
  const restored = doc?.pixels && doc.history[move](doc.pixels);
  if (restored) {
    const resized = restored.width !== doc.pixels.width || restored.height !== doc.pixels.height;
    doc.pixels = restored;
    doc.view = resized ? null : doc.view;
    touched(doc);
  }
}

export const undo = () => step('undo');

export const redo = () => step('redo');
