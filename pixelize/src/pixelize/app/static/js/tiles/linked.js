import { isUnsent } from '../linked-doc.js';

// A tab that shows a picture of a tile set: { set, picture, edition, drawn, base, version, colours, by, work }.
// `base` is the picture as the server last had it, null until it came, and `version` the doc's own when that was
// looked at. `colours` are those of the whole set: a room has hundreds more, all made by its shade.

const TITLES = {
  room: 'Test room',
  'bare-kit': 'Tiles',
  'bare-mat': 'Long tiles',
  kit: 'Tiles',
  mat: 'Long tiles',
  fill: 'Middle',
  fringe: 'Hanging edge',
  cover: 'Grass',
  corner: 'Corner stones',
  decor: 'Decor',
  pixels: 'All pieces',
};

const DRESSED = { kit: 'Tiles with grass', mat: 'Long tiles with grass' };

export const linkTo = (set, picture) => ({ set, picture, edition: null, drawn: null, base: null, version: null, colours: null, by: '', work: null });

export const canPolish = (picture) => Object.hasOwn(TITLES, picture);

export const titleOf = (set, picture) => (set.made.includes('cover') && DRESSED[picture]) || TITLES[picture];

// What one can draw on: the room first, as it shows how all of them look together.
export const picturesToPolish = (set) => ['room', ...Object.keys(TITLES).filter((name) => set.made.includes(name)), 'pixels'];

const count = (number) => number.toLocaleString('en');

// Changes drawn on art that a remake painted otherwise are kept aside, and come back when that art does.
export function byHandWords({ polished, unfit }) {
  const drawn = polished ? `${count(polished)} changed by hand` : '';
  const lost = unfit ? `${count(unfit)} no longer fit` : '';

  return [drawn, lost].filter(Boolean).join(', ');
}

export const isShownBy = (doc, { number }, picture) => doc.ofSet?.set === number && doc.ofSet.picture === picture;

export const hasUnsent = (doc) => isUnsent(doc, doc.ofSet);
