import { el } from '/js/dom.js';
import { clockText } from './progress.js';

const SECOND = 1000;

// A screen reader would read out every second of it.
export const clock = (since) => el('span', { class: 'review-clock', 'aria-hidden': 'true', 'data-since': String(since) }, clockText(since, Date.now()));

export function startClocks() {
  setInterval(() => {
    for (const shown of document.querySelectorAll('.review-clock')) {
      shown.textContent = clockText(Number(shown.dataset.since), Date.now());
    }
  }, SECOND);
}
