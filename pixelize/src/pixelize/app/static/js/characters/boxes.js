import { refreshLinks } from './link.js';
import { notify, persist } from './storage.js';
import { draw, stop, ui, view } from './view.js';

function point(event) {
  const rect = ui('guides').getBoundingClientRect();
  const size = view.ctx.actor.size;
  const px = (v) => Math.max(0, Math.min(size - 1, Math.floor(v * size / rect.width)));
  return { x: px(event.clientX - rect.x), y: px(event.clientY - rect.y) };
}

function area(a, b) {
  return { x: Math.min(a.x, b.x), y: Math.min(a.y, b.y), width: Math.abs(a.x - b.x) + 1, height: Math.abs(a.y - b.y) + 1 };
}

function finish(rect) {
  const { actor, animation, track, part } = view.ctx;
  if (view.mode === 'protect') {
    for (let i = 0; i < animation.count; i++) part.locks.push({ ...rect, x: rect.x + i * actor.size });
    refreshLinks(view.ctx);
  } else {
    track.frames[view.index][view.mode] = rect;
  }
  persist(actor);
  view.mode = view.drag = null;
  ui('guides').style.cursor = '';
  draw();
}

export function boxes() {
  const surface = ui('guides');
  for (const key of ['hit', 'hurt', 'protect']) {
    ui(key).onclick = () => {
      stop();
      view.mode = key;
      ui('guide').checked = true;
      surface.style.cursor = 'crosshair';
      notify(key === 'protect' ? 'Drag over this layer to protect the same area in every frame.' : 'Drag a box over this frame.');
    };
  }
  let start;
  surface.onpointerdown = (event) => {
    if (!view.mode) return;
    start = point(event);
    surface.setPointerCapture(event.pointerId);
  };
  surface.onpointermove = (event) => {
    if (!start || !view.mode) return;
    view.drag = area(start, point(event));
    draw();
  };
  surface.onpointerup = (event) => {
    if (start && view.mode) finish(area(start, point(event)));
    start = null;
  };
  surface.onpointercancel = () => { start = view.drag = null; draw(); };
}
