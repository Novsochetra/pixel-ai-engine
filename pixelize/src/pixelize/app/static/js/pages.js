import { byId } from './dom.js';
import { state, update } from './store.js';

// The Agents, the Tiles and the Scenes page lie over the editor, which goes on under them. Each has an address of its
// own, so Back leaves it and it can be opened straight away.
const SECTIONS = { agents: 'agents', tiles: 'tiles-page', scenes: 'scenes-page', vfx: 'vfx-page', characters: 'characters-page' };
const PAGES = Object.keys(SECTIONS);
const COVERED = ['.optionsbar', '.tabs', '.agent-arts', '.workspace', '.statusbar'];

export function pageAt(hash) {
  const [name, part = ''] = hash.replace(/^#/, '').split('/');

  return PAGES.includes(name) ? { page: name, part } : { page: 'editor', part: '' };
}

function follow() {
  const { page } = pageAt(location.hash);
  document.body.dataset.page = page;
  for (const name of PAGES) {
    byId(SECTIONS[name]).hidden = name !== page;
    byId(`${name}-toggle`).setAttribute('aria-pressed', String(name === page));
  }

  COVERED.forEach((part) => (document.querySelector(part).inert = page !== 'editor'));
  update({ page });
}

export function openPage(name) {
  location.hash = name === 'editor' ? '' : `#${name}`;
}

export const switchPage = (name) => openPage(state.page === name ? 'editor' : name);

// A server with a password has none of these pages.
export function turnOffPage(name) {
  byId(`${name}-toggle`).hidden = true;
  if (state.page === name) {
    openPage('editor');
  }
}

export function listenToPages() {
  window.addEventListener('hashchange', follow);
  for (const name of PAGES) {
    byId(`${name}-toggle`).addEventListener('click', () => switchPage(name));
    byId(`${name}-close`).addEventListener('click', () => openPage('editor'));
  }

  follow();
}
