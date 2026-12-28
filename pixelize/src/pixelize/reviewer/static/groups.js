// Places that touch are fixed by one Claude, one after the other: two at once would draw on the same
// pixels, and each would take the other's work for the art.
const APART = 4;

const isNear = ([left, top, right, bottom], [otherLeft, otherTop, otherRight, otherBottom]) =>
  left - APART <= otherRight && otherLeft - APART <= right && top - APART <= otherBottom && otherTop - APART <= bottom;

export function groupsOf(places) {
  let groups = [];
  for (const place of places) {
    const isTouching = (group) => group.some(({ area }) => isNear(area, place.area));
    groups = [...groups.filter((group) => !isTouching(group)), [...groups.filter(isTouching).flat(), place]];
  }

  return groups.map((group) => group.toSorted((one, other) => one.number - other.number)).sort(([one], [other]) => one.number - other.number);
}

// Works on `most` at a time; the others wait for a free hand.
export async function eachAtOnce(items, most, work) {
  const waiting = [...items];
  const hand = async () => {
    while (waiting.length > 0) {
      await work(waiting.shift());
    }
  };

  await Promise.all(Array.from({ length: Math.min(most, items.length) }, hand));
}
