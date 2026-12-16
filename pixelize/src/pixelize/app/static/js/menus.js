import { menuGroups } from './commands.js';
import { byId, el } from './dom.js';

function item(entry, menu) {
  if (!entry) {
    return el('div', { class: 'menu__line', role: 'separator' });
  }

  const [label, keys, run] = entry;

  return el('button', {
    class: 'menu__item',
    type: 'button',
    role: 'menuitem',
    onClick: () => {
      menu.hidePopover();
      run();
    },
  }, el('span', {}, label), el('span', { class: 'menu__keys' }, keys));
}

// A menu is a popover under its button, so the browser closes it on Esc or a click outside.
function menu(name, entries) {
  const list = el('div', { class: 'menu', role: 'menu', popover: 'auto', 'aria-label': name });
  const button = el('button', { class: 'menu-button', type: 'button', 'aria-haspopup': 'menu', 'aria-expanded': 'false' }, name);
  list.append(...entries.map((entry) => item(entry, list)));
  list.addEventListener('toggle', (event) => button.setAttribute('aria-expanded', String(event.newState === 'open')));
  button.addEventListener('click', () => {
    entries.filter(Boolean).forEach(([, , , enabled], index) => {
      list.querySelectorAll('.menu__item')[index].disabled = enabled ? !enabled() : false;
    });
    const bounds = button.getBoundingClientRect();
    list.togglePopover();
    // A menu near the right edge of a phone would run off it, so it moves left to fit.
    const left = Math.max(4, Math.min(bounds.left, innerWidth - list.offsetWidth - 4));
    list.style.inset = `${bounds.bottom + 2}px auto auto ${left}px`;
  });

  return [button, list];
}

export function buildMenus(actions) {
  byId('menus').replaceChildren(...menuGroups(actions).flatMap(([name, entries]) => menu(name, entries)));
}
