import { byId, el } from '/shared/js/dom.js';
import { pictureAddress } from './api.js';
import { shownMarks } from './marks.js';
import { state } from './state.js';
import { toStage, zoomLabel } from './view.js';

const stage = byId('stage');

export const stageSize = () => ({ width: stage.clientWidth, height: stage.clientHeight });

function place(element, { x, y, width, height }) {
  element.style.left = `${x}px`;
  element.style.top = `${y}px`;
  element.style.width = `${width}px`;
  element.style.height = `${height}px`;
}

export function showPictures() {
  const shots = state.data.shots.filter((shot) => shot.zone === state.zone && shot.kind === state.kind);
  const pictures = shots.map((shot) => {
    const picture = el('img', { src: pictureAddress(state.scan, shot.shot, state.data.takenAt), alt: '' });
    picture.draggable = false;
    place(picture, shot);

    return picture;
  });

  byId('world').replaceChildren(...pictures);
}

function markButton(mark, number, choose) {
  const button = el(
    'button',
    { type: 'button', class: 'mark', title: mark.words, 'aria-label': `${number}. ${mark.words}` },
    el('span', { class: 'mark__number' }, String(number)),
  );
  button.dataset.sure = mark.sure;
  button.dataset.by = mark.foundBy;
  button.setAttribute('aria-current', String(mark.id === state.chosen));
  button.addEventListener('click', () => choose(mark));
  place(button, toStage(state.view, mark));

  return button;
}

export function showStage(choose) {
  const { left, top, zoom } = state.view;
  byId('world').style.transform = `scale(${zoom}) translate(${-left}px, ${-top}px)`;
  byId('zoom').value = zoomLabel(zoom);

  const marks = shownMarks(state.data.report.marks, state.zone, state.shown);
  byId('marks').replaceChildren(...marks.map((mark, at) => markButton(mark, at + 1, choose)));

  stage.dataset.circling = String(state.circling);
  byId('hint').hidden = !state.circling || state.circle !== null;
  byId('drawn').hidden = state.circle === null;
  if (state.circle) {
    place(byId('drawn'), toStage(state.view, state.circle));
  }
}
