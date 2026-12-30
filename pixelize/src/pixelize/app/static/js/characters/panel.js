import { el } from '../dom.js';
import { fillEffects } from './effects.js';
import { context, templates, addAnimation, layer } from './model.js';
import { actors, create, persist } from './storage.js';
import { pick, rebuild, stop, ui, view } from './view.js';

function layers(ctx) {
  const list = ctx.track.layers;
  ui('layers').replaceChildren(...list.map((part, i) => {
    const shown = el('input', { type: 'checkbox', checked: !part.hidden, 'aria-label': 'Show ' + part.name, onChange: () => {
      part.hidden = !shown.checked;
      persist(ctx.actor);
      rebuild();
    } });
    const raise = el('button', { class: 'pick', disabled: i === list.length - 1, title: 'Move forward', onClick: () => {
      list.splice(i, 1);
      list.splice(i + 1, 0, part);
      persist(ctx.actor);
      select({ ...ctx, part }, view.index);
    } }, '↑');
    const button = pick(part.name, part === ctx.part, () => select({ ...ctx, part }, view.index));
    return el('div', {}, shown, button, raise);
  }).reverse());
}

export function select(ctx, index = 0) {
  stop();
  Object.assign(view, { ctx, index, mode: null, drag: null });
  const { actor, animation, track, part } = ctx;
  ui('guides').style.cursor = '';
  ui('actor').replaceChildren(...actors.map((a) => new Option(a.name, a.id, false, a === actor)));
  ui('states').replaceChildren(...actor.animations.map((a) =>
    pick(`${a.name} · ${a.count}`, a === animation, () => select(context(actor, a)))));
  ui('ways').replaceChildren(...animation.tracks.map((t) =>
    pick(t.direction, t === track, () => select(context(actor, animation, t)))));
  layers(ctx);
  ui('title').textContent = [actor.name, animation.name, track.direction, part.name].join(' / ');
  ui('help').textContent = `Import a ${actor.size} × ${actor.size} frame or a ${actor.size * animation.count} × ${actor.size} strip. Top layer draws last.`;
  ui('silhouette').checked = Boolean(part.silhouette);
  ui('lock').checked = part.locked;
  ui('palette').checked = Boolean(part.allowed);
  ui('loop').checked = track.loop;
  ui('copy').disabled = animation.count === 1;
  for (const key of ['pivotX', 'pivotY', 'ground']) {
    ui(key).max = actor.size;
    ui(key).value = actor[key];
  }
  ui('search').value = '';
  fillEffects(track.effect?.id ?? 'saved/' + track.effect?.name);
  for (const key of ['x', 'y']) ui(key).value = track.effect?.[key] ?? 0;
  rebuild();
}

function open(kind) {
  stop();
  for (const key of ['size', 'directions', 'count']) ui(key).disabled = kind === 'layer' || (key === 'size' && kind !== 'actor');
  const actor = kind === 'actor';
  const motion = kind === 'animation';
  ui('form').dataset.kind = kind;
  ui('heading').textContent = actor ? 'New character' : motion ? 'Add animation' : 'Add layer';
  ui('template').parentElement.hidden = !motion;
  ui('size').parentElement.hidden = !actor;
  ui('directions').parentElement.hidden = ui('count').parentElement.hidden = !motion && !actor;
  ui('directions').value = motion ? view.ctx.actor.directions : 1;
  ui('template').value = 'Walk';
  ui('name').value = actor ? '' : motion ? 'Walk' : 'Weapon';
  ui('count').value = motion ? 8 : 4;
  ui('tip').textContent = actor ? 'Starts with an empty Idle strip. Import PNG or draw in Edit pixels.' :
    motion ? 'Templates set a name and frame count. Draw each pose or ask an agent.' : 'Adds a transparent layer to this direction.';
  ui('dialog').showModal();
  ui('name').focus();
}

function submit() {
  const kind = ui('form').dataset.kind;
  const name = ui('name').value.trim();
  const settings = { count: Number(ui('count').value), directions: Number(ui('directions').value) };
  const ctx = view.ctx;
  if (kind === 'actor') {
    select(context(create({ character: name, size: Number(ui('size').value), ...settings })));
  } else if (kind === 'animation') {
    const a = addAnimation(ctx.actor, { ...settings, animation: name });
    select(context(ctx.actor, a));
  } else {
    if (ctx.track.layers.some((p) => p.name === name)) throw new Error('Use a different layer name.');
    const part = layer(name);
    ctx.track.layers.push(part);
    select({ ...ctx, part }, view.index);
  }
  persist(view.ctx.actor);
  ui('dialog').close();
}

export function forms() {
  ui('template').replaceChildren(...[...Object.keys(templates), 'Custom'].map((key) => new Option(key, key)));
  ui('template').onchange = () => {
    const value = ui('template').value;
    ui('name').value = value === 'Custom' ? '' : value;
    ui('count').value = templates[value] ?? 6;
  };
  ui('actor').onchange = () => select(context(actors.find((a) => a.id === ui('actor').value)));
  ui('create').onclick = () => open('actor');
  ui('add').onclick = () => open('animation');
  ui('layer').onclick = () => open('layer');
  ui('cancel').onclick = () => ui('dialog').close();
  ui('form').onsubmit = (event) => {
    event.preventDefault();
    try {
      submit();
    } catch (error) {
      ui('tip').textContent = error.message;
    }
  };
}
