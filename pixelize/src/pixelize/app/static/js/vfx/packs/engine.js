import { render as renderCodex } from './render-codex.js';
import { render as renderPixelfx } from './render-pixelfx.js';
import { packs } from './meta.js';

const renderers = { pixelfx: renderPixelfx, codex: renderCodex };

export const packById = (id) => packs.find((pack) => pack.id === id);

export async function renderPack(recipe, thumb = false) {
  const renderer = renderers[recipe.pack];
  if (!renderer) throw new Error('Choose an effect from a known FX pack.');

  return renderer(recipe, thumb);
}
