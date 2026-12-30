import { layerOf } from '../../decode.js';
import { byId, el } from '../../dom.js';
import { cell } from '../preview.js';
import { renderPack } from './engine.js';
import { packs } from './meta.js';

const categoriesOf = (pack) => [...new Set(pack.effects.map((effect) => effect.category))];
const labelOf = (name) => name[0].toUpperCase() + name.slice(1).replace(/-/g, ' ');

function currentPack() {
  return packs.find((pack) => pack.id === byId('fx-pack').value) ?? packs[0];
}

function fillCategories() {
  const select = byId('fx-pack-category');
  const categories = categoriesOf(currentPack());
  const keep = categories.includes(select.value) ? select.value : '';
  select.replaceChildren(new Option('All categories', ''), ...categories.map((name) => new Option(labelOf(name), name)));
  select.value = keep;
}

function renderThumb(button, recipe) {
  renderPack(recipe, true).then((buffer) => {
    if (!button.isConnected) return;
    button.prepend(cell(layerOf(buffer), 0, buffer.width));
    button.disabled = false;
  }).catch(() => {
    button.title = 'Could not render this effect.';
  });
}

function tileOf(pack, effect, choose, watch) {
  const recipe = { effect: 'pack', pack: pack.id, ...effect };
  const button = el('button', { class: 'fx-tile' }, effect.name);
  button.disabled = true;
  button.onclick = () => choose(recipe, null, button);
  watch(button, () => renderThumb(button, recipe));

  return button;
}

let observer;

function watcher() {
  observer?.disconnect();
  if (typeof IntersectionObserver === 'undefined') {
    return (button, show) => show();
  }

  observer = new IntersectionObserver((entries) => {
    for (const entry of entries) {
      if (!entry.isIntersecting) continue;
      observer.unobserve(entry.target);
      entry.target.show?.();
    }
  }, { rootMargin: '120px' });

  return (button, show) => {
    button.show = show;
    observer.observe(button);
  };
}

function fillTiles(choose) {
  const pack = currentPack();
  const category = byId('fx-pack-category').value;
  const list = pack.effects.filter((effect) => !category || effect.category === category);
  const watch = watcher();
  byId('fx-pack-presets').replaceChildren(...list.map((effect) => tileOf(pack, effect, choose, watch)));
}

export function startPacks(choose) {
  const select = byId('fx-pack');
  select.replaceChildren(...packs.map((pack) => new Option(pack.name, pack.id)));
  select.onchange = () => {
    fillCategories();
    fillTiles(choose);
  };
  byId('fx-pack-category').onchange = () => fillTiles(choose);
  fillCategories();
  fillTiles(choose);
}
