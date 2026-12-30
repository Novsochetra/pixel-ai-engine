import { byId, el } from '/js/dom.js';
import { shownRect } from '/js/player/sheet.js';
import { shownSelection } from '/js/select/selection.js';
import { activeDoc, onChange, state } from '/js/store.js';
import { tip } from '/js/tips.js';
import { withAsked } from './asked.js';
import { fix, stopFix } from './fix.js';
import { recordOf, setRecord, sizeOf } from './records.js';

// In the selection's bar: say what looks off in the selected part, and Claude mends only that.

const PRICE = 'Claude sees the art around it, and changes only this part. A small part costs about 5 to 30 cents. Undo takes it back.';
const EDGE = 4;
const parts = {};

function askAbout(doc, part, words) {
  const { index, found } = withAsked(recordOf(doc).found, { part, words, frame: shownRect(doc), size: sizeOf(doc) });
  setRecord(doc, { found, chosen: index, error: '' });

  return fix(doc);
}

function send(event) {
  event.preventDefault();
  const area = shownSelection()?.area;
  parts.form.hidePopover();
  if (area) {
    askAbout(activeDoc(), area, parts.words.value);
    parts.words.value = '';
  }
}

function open() {
  if (recordOf(activeDoc()).fixing) {
    stopFix(activeDoc());

    return;
  }

  parts.form.togglePopover();
  const { left, bottom } = parts.button.getBoundingClientRect();
  parts.form.style.inset = `${bottom + EDGE}px auto auto ${Math.max(EDGE, Math.min(left, innerWidth - parts.form.offsetWidth - EDGE))}px`;
  parts.words.focus();
}

function render() {
  const { fixing, isBusy } = recordOf(activeDoc());
  const isFixing = Boolean(fixing);
  parts.button.textContent = isFixing ? 'Stop Claude' : 'Fix with Claude';
  parts.button.disabled = !isFixing && (isBusy || !shownSelection());
  tip(parts.button, isFixing
    ? { name: 'Stop Claude', words: 'Each drawing that was whole stays.' }
    : { name: 'Fix with Claude', words: 'Select a part that looks off. Claude mends only that part, and you see each stroke.' });
  // Without the Select tool the bar is hidden, and the form would hang alone over the picture.
  if (state.tool !== 'select' && parts.form.matches(':popover-open')) {
    parts.form.hidePopover();
  }
}

export function startAsking() {
  parts.button = el('button', { class: 'text-button ask-part', id: 'ask-part', type: 'button', 'aria-haspopup': 'dialog', onClick: open });
  parts.words = el('input', { class: 'review-what', type: 'text', maxlength: '300', autocomplete: 'off', placeholder: 'The hand has six fingers', 'aria-describedby': 'ask-part-price' });
  parts.form = el('form', { class: 'menu ask-form', popover: 'auto', role: 'dialog', 'aria-label': 'Fix this part with Claude', onSubmit: send },
    el('label', { class: 'ask-form__field' }, el('span', { class: 'ask-form__title' }, 'What looks off? You can leave it empty.'), parts.words),
    el('p', { class: 'note', id: 'ask-part-price' }, PRICE),
    el('div', { class: 'actions' }, el('button', { class: 'primary-button', type: 'submit' }, 'Fix this part')));
  byId('select-bar').append(parts.button);
  document.body.append(parts.form);
  // Closed, the form gives its button the focus back, and the button's tip would then cover the picture.
  parts.form.addEventListener('beforetoggle', () => { delete parts.button.dataset.tip; });
  parts.form.addEventListener('toggle', render);
  onChange(render);
  render();
}
