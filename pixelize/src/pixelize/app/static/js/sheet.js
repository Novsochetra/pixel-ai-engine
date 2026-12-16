import { byId } from './dom.js';

// On a narrow screen the panels live in a sheet that slides up over the canvas.
const dock = byId('dock');
const toggle = byId('sheet-toggle');
const scrim = byId('sheet-scrim');
const head = byId('sheet-head');

const isOpen = () => document.body.dataset.sheet === 'open';

export function setSheet(open) {
  if (open === isOpen()) {
    return;
  }

  document.body.dataset.sheet = open ? 'open' : 'closed';
  toggle.setAttribute('aria-expanded', String(open));
  scrim.hidden = !open;
  (open ? byId('sheet-done') : toggle).focus({ preventScroll: true });
}

// Dragging the head down past a quarter of the sheet closes it; a shorter drag springs back.
function listenToDrag() {
  let start = null;

  head.addEventListener('pointerdown', (event) => {
    if (event.target.closest('button')) {
      return;
    }

    head.setPointerCapture(event.pointerId);
    start = event.clientY;
    dock.dataset.dragging = 'true';
  });

  head.addEventListener('pointermove', (event) => {
    if (start !== null) {
      dock.style.translate = `0 ${Math.max(0, event.clientY - start)}px`;
    }
  });

  const release = (event) => {
    if (start === null) {
      return;
    }

    const dragged = event.clientY - start;
    start = null;
    dock.dataset.dragging = 'false';
    dock.style.translate = '';
    if (dragged > Math.min(96, dock.offsetHeight / 4)) {
      setSheet(false);
    }
  };

  head.addEventListener('pointerup', release);
  head.addEventListener('pointercancel', release);
}

export function listenToSheet() {
  toggle.addEventListener('click', () => setSheet(!isOpen()));
  byId('sheet-done').addEventListener('click', () => setSheet(false));
  scrim.addEventListener('click', () => setSheet(false));
  window.addEventListener('keydown', (event) => event.key === 'Escape' && isOpen() && setSheet(false));
  listenToDrag();
}
