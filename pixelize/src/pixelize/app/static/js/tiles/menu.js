import { el } from '../dom.js';

const EDGE = 4;

function item(entry, list) {
  if (!entry) {
    return el('div', { class: 'menu__line', role: 'separator' });
  }

  const { title, note = '', isOn, isOff = false, run } = entry;
  const role = isOn === undefined ? 'menuitem' : 'menuitemcheckbox';
  const press = () => {
    list.hidePopover();
    run();
  };

  return el('button', { class: 'menu__item', type: 'button', role, 'aria-checked': String(Boolean(isOn)), disabled: isOff, onClick: press },
    el('span', { class: 'menu__name' }, title), el('span', { class: 'menu__keys' }, note));
}

// A menu near the right edge would run off the page, so it moves left to fit.
function placeUnder(button, list) {
  const { left, bottom } = button.getBoundingClientRect();
  const most = innerWidth - list.offsetWidth - EDGE;
  list.style.inset = `${bottom + 2}px auto auto ${Math.max(EDGE, Math.min(left, most))}px`;
}

// A list under its button, filled each time it opens. The browser closes it on Esc or a press outside.
export function menuUnder(button, name, entriesOf) {
  const list = el('div', { class: 'menu tiles-menu', role: 'menu', popover: 'auto', 'aria-label': name });
  button.after(list);
  button.popoverTargetElement = list;
  button.setAttribute('aria-haspopup', 'menu');
  list.addEventListener('beforetoggle', ({ newState }) => {
    if (newState === 'open') {
      list.replaceChildren(...entriesOf().map((entry) => item(entry, list)));
    }
  });
  list.addEventListener('toggle', ({ newState }) => {
    if (newState === 'open') {
      placeUnder(button, list);
      list.querySelector('.menu__item:not(:disabled)')?.focus();
    }
  });
}
