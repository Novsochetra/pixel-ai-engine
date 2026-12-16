import { pngBlob } from './decode.js';
import { download } from './dom.js';
import { exportNames, fileName } from './names.js';
import { scaleUp } from './pixels.js';
import { zip } from './zip.js';

const scaled = (doc, scale) => (scale > 1 ? scaleUp(doc.pixels, scale) : doc.pixels);

export async function exportDoc(doc, scale) {
  download(await pngBlob(scaled(doc, scale)), fileName(doc.name, scale));
}

export async function exportAll(docs, scale) {
  const ready = docs.filter((doc) => doc.pixels);
  const names = exportNames(
    ready.map((doc) => doc.name),
    scale,
  );
  const files = [];
  for (const [index, doc] of ready.entries()) {
    const blob = await pngBlob(scaled(doc, scale));
    files.push({ name: names[index], bytes: new Uint8Array(await blob.arrayBuffer()) });
  }

  download(new Blob([zip(files)], { type: 'application/zip' }), 'pixelize.zip');
}
