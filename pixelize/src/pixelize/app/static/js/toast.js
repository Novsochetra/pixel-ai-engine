import { byId, el } from './dom.js';

let timer = 0;

// A note goes away by itself; an error stays until it is closed, so it is read.
export function showToast(message, kind = 'note') {
  const toast = byId('toast');
  clearTimeout(timer);
  toast.dataset.kind = kind;
  toast.replaceChildren(
    el('span', {}, message),
    el('button', { class: 'button icon-button', type: 'button', 'aria-label': 'Close', onClick: () => toast.replaceChildren() }, '×'),
  );
  if (kind !== 'error') {
    timer = setTimeout(() => toast.replaceChildren(), 3000);
  }
}
