import { pause } from '../player/playback.js';
import { onChange, state } from '../store.js';
import { cell } from '../vfx/preview.js';
import { boxes } from './boxes.js';
import { exportCharacter } from './bundle.js';
import { register } from './commands.js';
import { inspect, sheet } from './compose.js';
import { editing, safe } from './editing.js';
import { refreshLinks, sync } from './link.js';
import { context, locate } from './model.js';
import { forms, select } from './panel.js';
import { sample } from './sample.js';
import { actors, create, notify, persist, ready } from './storage.js';
import { display, draw, pick, play, rebuild, stop, ui, view } from './view.js';

let visible = false;
let loaded = false;

function changes(ctx, index) {
  if (ctx.track !== view.ctx?.track || !visible) return;
  if (index !== undefined && index < ctx.animation.count) view.index = index;
  rebuild();
}

async function show() {
  await ready();
  if (!visible) return;
  if (!actors.length) {
    const actor = create({ character: 'Scout', size: 32 });
    sample(actor);
    persist(actor);
  }
  loaded = true;
  sync(changes);
  const ctx = view.ctx ?? context(actors[0]);
  const active = state.docs.find((doc) => doc.id === state.activeId);
  const link = active?.character && locate(actors, active.character.part);
  const index = link && active.sheet?.index < link.animation.count ? active.sheet.index : view.index;
  select(link ?? ctx, Math.min(index, (link ?? ctx).animation.count - 1));
}

let lastSpot;
function followAgent() {
  const doc = state.docs.find((d) => d.character?.part === view.ctx.part.id);
  if (!doc || lastSpot === doc.spot) return;
  lastSpot = doc.spot;
  if (!view.timer && lastSpot?.area) {
    const index = Math.floor(lastSpot.area.x / view.ctx.actor.size);
    if (index >= 0 && index < view.ctx.animation.count) display(index);
  } else draw();
}

function render() {
  if (loaded) sync(changes);
  if (visible && view.ctx && state.page === 'characters') followAgent();
  if (visible === (state.page === 'characters')) return;
  visible = !visible;
  if (visible) {
    pause();
    show().catch((error) => notify(error.message));
  } else stop();
}

function check() {
  const { issues } = inspect(view.ctx);
  ui('warnings').replaceChildren(...issues.map(({ type, frame }) =>
    pick(`#${frame} · ${type}`, false, () => display(frame - 1))));
  if (!issues.length) ui('warnings').textContent = 'No alignment or pixel warnings.';
}

export function startCharacters() {
  register((ctx, index = 0) => {
    loaded = true;
    select(ctx, index);
  });
  forms();
  editing();
  boxes();
  ui('play').onclick = play;
  ui('check').onclick = safe(check);
  ui('pin').onclick = safe(() => {
    const ctx = view.ctx;
    ctx.actor.reference = { name: ctx.animation.name + ' frame ' + (view.index + 1), url: cell(sheet(ctx), view.index).toDataURL() };
    ui('ref').checked = true;
    persist(ctx.actor);
    refreshLinks(ctx);
    rebuild();
  });
  ui('export').onclick = safe(() => exportCharacter(view.ctx, ui('format').value));
  onChange(render);
  ready().then(() => {
    loaded = true;
    sync(changes);
  }).catch((error) => notify(error.message));
}
