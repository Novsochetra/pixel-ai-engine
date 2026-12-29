import { byId, el, icon } from '../dom.js';
import { menuUnder } from '../tiles/menu.js';
import { tip } from '../tips.js';
import { zoomText } from '../view.js';
import { takeBackEntries } from './acts.js';
import { chooseHero } from './adding.js';
import { END, EVERY, GROUPS } from './bar-facts.js';
import { lookCloser, showScreen, showWhole, stepBack } from './camera.js';
import { openRecolour, openSets } from './colours.js';
import { model } from './model.js';
import { exportFiles } from './requests.js';
import { openNewScene, openSettings, removeScene, showScene } from './settings.js';
import { zoneEntries } from './zones.js';

// One compact bar over the stage. Its buttons are pictures, and each says on a card what it does.

const nameOf = ({ name }) => (typeof name === 'function' ? name() : name);

const idOf = ({ id }) => `scenes-do-${id}`;

const buttonOf = (entry) => el('button', { class: 'icon-button', id: idOf(entry), type: 'button', onClick: () => entry.run() }, icon(entry.icon), entry.count ? el('span', { class: 'scenes__count' }) : null);

const groupOf = ([name, buttons]) => el('div', { class: 'scenes__group', role: 'group', 'aria-label': name }, ...buttons.map(buttonOf));

const inFolders = () => [...model.list].sort((one, other) => one.folder.localeCompare(other.folder) || one.number - other.number);

const sceneEntries = () => [
  ...inFolders().map(({ number, name, folder }) => ({ title: name, note: folder, isOn: number === model.chosen, run: () => showScene(number) })),
  null,
  { title: 'New scene…', run: openNewScene },
];

const moreEntries = () => [
  { title: 'Name and size…', run: openSettings },
  { title: 'Stand a hero in the screen…', run: chooseHero },
  null,
  { title: 'Show the game screen', note: '1', run: showScreen },
  { title: 'Show the whole scene', note: '0', run: showWhole },
  null,
  ...takeBackEntries(),
  { title: 'Colour sets…', run: openSets },
  { title: model.selected.size ? 'Put the chosen layers on a colour set…' : 'Put all on a colour set…', run: openRecolour },
  null,
  { title: 'Export files for the game', run: exportFiles },
  { title: 'Remove this scene…', run: removeScene },
];

function buildEnd() {
  const zoom = (id, sign, name, key, run) => {
    const button = el('button', { class: 'icon-button', id, type: 'button', onClick: run }, sign);
    tip(button, { name, key });

    return button;
  };
  const zones = el('button', { class: 'text-button scenes__opens', id: 'scenes-zones', type: 'button' }, 'Zones');
  const more = el('button', { class: 'text-button scenes__opens', id: 'scenes-more', type: 'button' }, 'More');
  byId('scenes-end').append(
    zoom('scenes-out', '−', 'Zoom out', '−', stepBack), el('output', { class: 'scenes__zoom', id: 'scenes-zoom' }), zoom('scenes-in', '+', 'Zoom in', '+', lookCloser),
    zones, ...END.map(buttonOf), more);
  tip(zones, { name: 'Zones', words: 'Jump to a zone, or name a new one.' });
  tip(more, { name: 'More', words: 'Size, hero, colour sets, files, and taking back an agent’s change.' });
  menuUnder(zones, 'Zones', zoneEntries);
  menuUnder(more, 'More', moreEntries);
}

export function buildBar() {
  byId('scenes-tools').append(...GROUPS.map(groupOf));
  buildEnd();
  tip(byId('scenes-choose'), { name: 'Scenes', words: 'Choose a scene, or make a new one.' });
  menuUnder(byId('scenes-choose'), 'Scenes', sceneEntries);
}

export function renderBar() {
  byId('scenes-choose').replaceChildren(el('span', { class: 'scenes__name' }, model.scene?.name ?? '…'));
  byId('scenes-colours').textContent = model.scene ? `${model.scene.colours} colours` : '';
  byId('scenes-zoom').textContent = model.view ? zoomText(model.view.zoom) : '';
  for (const entry of EVERY) {
    const button = byId(idOf(entry));
    tip(button, { ...entry, name: nameOf(entry) });
    button.disabled = !model.scene || (entry.can ? !entry.can() : false);
    if (entry.isOn) {
      button.setAttribute('aria-pressed', String(Boolean(entry.isOn())));
    }

    if (entry.count) {
      button.querySelector('.scenes__count').textContent = entry.count() || '';
    }
  }
}
