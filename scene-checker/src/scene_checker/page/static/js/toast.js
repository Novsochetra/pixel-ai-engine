import { byId, el } from '/shared/js/dom.js';

const STAYS = 6000;
let timer = 0;

export function toast(words, undo) {
  const box = byId('toast');
  clearTimeout(timer);
  box.hidden = false;
  box.replaceChildren(words);
  if (undo) {
    const button = el('button', { type: 'button' }, 'Undo');
    button.addEventListener('click', () => {
      box.hidden = true;
      undo();
    });
    box.append(button);
  }

  timer = setTimeout(() => {
    box.hidden = true;
  }, STAYS);
}
