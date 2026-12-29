import { answer } from './api.js';
import { state, update } from './store.js';

// The user's own sets of colours. They stand among the classic palettes in every list of them.

export const ownSets = (options) => options.palettes.filter(({ own }) => own);

export const isOwnSet = (options, name) => ownSets(options).some(({ value }) => value === name);

export const coloursAsked = ({ palette, free }) => ({ palette, ...(Number(free) > 0 && { free: Number(free) }) });

// An agent may have made one since the page opened.
export async function refreshSets() {
  const { palettes } = await fetch('/api/palettes').then(answer);
  const classic = state.options.palettes.filter(({ own }) => !own);
  const now = [...classic, ...palettes];
  if (JSON.stringify(now) !== JSON.stringify(state.options.palettes)) {
    update({ options: { ...state.options, palettes: now } });
  }
}

export async function askSets(action, body) {
  const told = await fetch(`/api/palettes/${action}`, { method: 'POST', body: JSON.stringify(body) }).then(answer);
  await refreshSets();

  return told;
}
