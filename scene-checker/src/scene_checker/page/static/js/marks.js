const FAULTS = {
  'pixel-size': 'Pixel size',
  'slant-cut': 'Slanted cut',
  'walk-line': 'Walk line',
  colours: 'Colours',
  plastic: 'Plastic',
  repeat: 'Repeats',
  loose: 'Loose pixels',
};
const FOUND = { code: 'found by code', eyes: 'found by eyes', user: 'your circle' };

export function shownMarks(marks, zone, shown) {
  const wanted = marks.filter((mark) => mark.zone === zone && (mark.state === 'open') === (shown === 'open'));
  const rank = (mark) => (mark.foundBy === 'user' ? 0 : mark.sure === 'high' ? 1 : 2);

  return wanted.toSorted((one, other) => rank(one) - rank(other) || one.x - other.x);
}

export const openIn = (marks, zone) =>
  marks.filter((mark) => mark.zone === zone && mark.state === 'open').length;

export function factsOf(mark) {
  const name = FAULTS[mark.fault] ?? mark.fault[0].toUpperCase() + mark.fault.slice(1).replaceAll('-', ' ');
  const sure = mark.sure === 'low' ? ', not sure' : '';
  const state = { fixed: ' · fixed', fine: ' · it is fine' }[mark.state] ?? '';

  return mark.foundBy === 'user' ? `${FOUND.user}${state}` : `${name}, ${FOUND[mark.foundBy]}${sure}${state}`;
}

// After a mark is settled, the one that takes its place in the list is next.
export function afterThis(marks, id) {
  const at = marks.findIndex((mark) => mark.id === id);

  return marks[at + 1] ?? marks[at - 1] ?? null;
}

export function stepFrom(marks, id, step) {
  if (!marks.length) {
    return null;
  }

  const at = marks.findIndex((mark) => mark.id === id);

  return at < 0 ? marks[0] : marks[(at + step + marks.length) % marks.length];
}

export function countWords(count, shown) {
  if (shown === 'done') {
    return `${count} done`;
  }

  return count === 1 ? '1 spot to look at' : `${count} spots to look at`;
}
