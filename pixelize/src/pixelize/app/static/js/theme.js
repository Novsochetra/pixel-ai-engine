import { byId, icon } from './dom.js';
import { changed } from './store.js';

const KEY = 'pixelize-theme';

export const currentTheme = () => document.documentElement.dataset.theme;

// The button shows where it goes: a sun in the dark theme, a moon in the light one.
function showSwitch() {
  const toLight = currentTheme() === 'dark';
  const button = byId('theme');
  button.replaceChildren(icon(toLight ? 'i-sun' : 'i-moon'));
  button.setAttribute('aria-label', toLight ? 'Light theme' : 'Dark theme');
}

export function switchTheme() {
  const next = currentTheme() === 'dark' ? 'light' : 'dark';
  document.documentElement.dataset.theme = next;
  localStorage.setItem(KEY, next);
  showSwitch();
  changed();
}

export function listenToTheme() {
  showSwitch();
  byId('theme').addEventListener('click', switchTheme);
}
