import { el } from './dom.js';

// A small card by a button that shows only a picture: its name, its key, and what it does. A button asks for one with
// `tip` below. It shows for a mouse that rests there and for the keyboard, never under a finger.

const REST = 350;
const EDGE = 6;
const card = el('div', { class: 'tip', role: 'tooltip', popover: 'manual', 'aria-hidden': 'true' });
let timer = 0;
let shownFor = null;

export function tip(button, { name, key = '', words = '' }) {
  button.setAttribute('aria-label', name);
  button.setAttribute('aria-description', words);
  const next = JSON.stringify({ name, key, words });
  if (button === shownFor && button.dataset.tip !== next) {
    hide();
  }

  button.dataset.tip = next;
}

function place(button) {
  const { left, right, top, bottom } = button.getBoundingClientRect();
  const { offsetWidth: width, offsetHeight: height } = card;
  const x = Math.min(Math.max(EDGE, (left + right - width) / 2), innerWidth - width - EDGE);
  const y = bottom + EDGE + height > innerHeight ? top - height - EDGE : bottom + EDGE;
  card.style.inset = `${Math.round(y)}px auto auto ${Math.round(x)}px`;
}

function hide() {
  clearTimeout(timer);
  shownFor = null;
  if (card.matches(':popover-open')) {
    card.hidePopover();
  }
}

// The card must not cover a menu the button just opened.
const mayShow = (button) => button.isConnected && !document.querySelector('.menu:popover-open');

function show(button) {
  const { name, key, words } = JSON.parse(button.dataset.tip);
  card.replaceChildren(el('strong', { class: 'tip__name' }, name), key ? el('kbd', { class: 'tip__key' }, key) : '', words ? el('span', { class: 'tip__words' }, words) : '');
  card.showPopover();
  place(button);
}

function wait(button, time) {
  if (button === shownFor) {
    return;
  }

  // From one button to the next, the card comes along at once.
  const isOpen = card.matches(':popover-open');
  hide();
  shownFor = button;
  timer = button ? setTimeout(() => mayShow(button) && show(button), isOpen ? 0 : time) : 0;
}

export function startTips() {
  document.body.append(card);
  document.addEventListener('pointerover', ({ target, pointerType }) => pointerType === 'mouse' && wait(target.closest('[data-tip]'), REST));
  document.addEventListener('focusin', ({ target }) => target.matches('[data-tip]:focus-visible') && wait(target, 0));
  document.addEventListener('focusout', hide);
  document.addEventListener('pointerdown', hide);
  document.addEventListener('keydown', hide);
  document.addEventListener('scroll', hide, { capture: true, passive: true });
}
