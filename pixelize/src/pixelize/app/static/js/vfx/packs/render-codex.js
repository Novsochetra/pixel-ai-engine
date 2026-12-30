import { makeBuffer } from '../../pixels.js';

const root = new URL('./codex/', import.meta.url);
const [width, height] = [240, 150];
let ready;
const loaded = new Set();

function loadScript(file) {
  return new Promise((resolve, reject) => {
    const script = document.createElement('script');
    script.src = new URL(file, root).href;
    script.onload = () => resolve();
    script.onerror = () => reject(new Error(`Could not load ${file}.`));
    document.head.append(script);
  });
}

function loadEngine() {
  ready ??= loadScript('pxfx.js').then(() => loadScript('kit.js'));

  return ready;
}

async function loadEffect(id) {
  await loadEngine();
  if (!loaded.has(id)) {
    await loadScript(`fx/${id}.js`);
    loaded.add(id);
  }

  return window.PXFX.get(id);
}

function paste(strip, view, frame) {
  const bytes = new Uint8Array(view.pix.buffer, view.pix.byteOffset, view.pix.byteLength);
  const stride = strip.width * 4;
  for (let y = 0; y < height; y++) {
    strip.data.set(bytes.subarray(y * width * 4, (y + 1) * width * 4), y * stride + frame * width * 4);
  }
}

export async function render(recipe, thumb = false) {
  const def = await loadEffect(recipe.id);
  const timing = window.PXFX.timing(def, {});
  const frames = thumb ? 1 : recipe.count;
  const strip = makeBuffer(width * frames, height);
  const view = new window.PXFX.View(null, width, height);
  view.mode = '25d';
  view.transparent = true;
  view.noProps = true;
  for (let i = 0; i < frames; i++) {
    const at = thumb ? timing.length * 0.35 : (recipe.loop ? i / recipe.count : i / Math.max(1, recipe.count - 1)) * timing.length;
    view.renderAt(def, at, timing, { noShake: true });
    paste(strip, view, i);
  }

  return strip;
}
