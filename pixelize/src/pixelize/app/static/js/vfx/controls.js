import { byId, el } from '../dom.js';
import { choices } from './design.js';
import { packById } from './packs/engine.js';
import { ranges } from './particles.js';

export function controls(recipe, refresh) {
  const box = byId('fx-controls');
  box.replaceChildren();
  function field(key, label, options) {
    const input = Array.isArray(options)
      ? el('select', {}, ...options.map((v) => new Option(v, v)))
      : el('input', options);
    const output = input.type === 'range' ? el('output', {}, String(recipe[key])) : null;
    input.value = String(recipe[key]);
    input.oninput = () => {
      recipe[key] = typeof recipe[key] === 'number' ? Number(input.value) : input.value;
      if (output) output.value = input.value;
      refresh();
    };
    box.append(el('label', {}, label, input, output));
  }

  const mode = el('select', {}, new Option('Loop', 'loop'), new Option('One shot', 'once'));
  mode.value = recipe.loop ? 'loop' : 'once';
  mode.onchange = () => {
    recipe.loop = mode.value === 'loop';
    refresh();
  };
  box.append(el('label', {}, 'Playback', mode));
  if (recipe.effect === 'sheet') {
    box.append(el('p', { class: 'note' }, 'Saved pixels and timing. Open in editor to paint or change frame durations.'));
    return;
  }

  if (recipe.effect === 'pack') {
    const source = packById(recipe.pack)?.name ?? recipe.pack;
    box.append(el('p', { class: 'note' }, `${source} · ${recipe.width} × ${recipe.height} px · ${recipe.count} frames. Open in editor to paint or change timing.`));
    return;
  }

  field('size', 'Frame (px)', choices.size);
  field('count', 'Frames', { type: 'range', min: 4, max: 16 });
  field('fps', 'FPS', choices.fps);
  if (recipe.effect === 'blank') return;
  field('colour', recipe.effect === 'particles' ? 'Start colour' : 'Tint', { type: 'color' });
  if (recipe.effect === 'particles') particleControls(box, field, recipe, refresh);
}

function particleControls(box, field, recipe, refresh) {
  field('endColour', 'End colour', { type: 'color' });
  box.append(el('h2', {}, 'Emitter'));
  field('shape', 'Shape', choices.shape);
  for (const [key, [label, min, max]] of Object.entries(ranges)) {
    if (key === 'direction') box.append(el('h2', {}, 'Motion'));
    if (key === 'opacity') box.append(el('h2', {}, 'Appearance'));
    field(key, label, { type: 'range', min, max });
  }
  box.append(el('button', { class: 'secondary-button', onClick: () => {
    recipe.seed = recipe.seed % 9999 + 1;
    refresh();
  } }, 'Shuffle particles'));
}
