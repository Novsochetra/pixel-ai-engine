import { byId, el } from '../dom.js';

// One small form over the page, for a name, a size or a choice.

export const field = (title, props) => el('label', { class: 'tile-field' }, el('span', { class: 'tile-part__title' }, title), el('input', { autocomplete: 'off', ...props }));

export const choice = (title, name, entries, chosen) => el('label', { class: 'tile-field' }, el('span', { class: 'tile-part__title' }, title),
  el('select', { name }, ...entries.map(([value, text]) => new Option(text, value, false, value === chosen))));

export const pair = (...fields) => el('div', { class: 'scene-pair' }, ...fields);

const button = (kind, title, props) => el('button', { class: `${kind}-button`, ...props }, title);

export function openForm({ title, words = '', fields, go, onGo, remove = null }) {
  const dialog = byId('scenes-dialog');
  const close = () => dialog.close();
  const onSubmit = (event) => {
    event.preventDefault();
    const given = new FormData(event.currentTarget);
    close();
    onGo(given);
  };

  const removal = remove && button('text', remove.title, { type: 'button', style: 'margin-inline-end: auto', onClick: () => {
    close();
    remove.run();
  } });
  dialog.setAttribute('aria-label', title);
  dialog.replaceChildren(el('form', { class: 'tile-form', onSubmit },
    el('h2', { class: 'tile-head__name' }, title),
    words ? el('p', { class: 'note' }, words) : null,
    ...fields.filter(Boolean),
    el('div', { class: 'actions scene-form__end' }, removal, button('secondary', 'Cancel', { type: 'button', onClick: close }), button('primary', go, { type: 'submit' }))));
  dialog.showModal();
}
