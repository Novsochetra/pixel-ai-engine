// Which part of a scene a review is about, and what it found there as notes. Nothing here touches the page.

// Claude shrinks a wider picture, and then no longer sees single pixels.
const WIDEST = 2576;

export function partToReview(view, canvas) {
  const area = {
    left: Math.max(Math.floor(view.left), canvas.left),
    top: Math.max(Math.floor(view.top), canvas.top),
    right: Math.min(Math.ceil(view.right), canvas.right),
    bottom: Math.min(Math.ceil(view.bottom), canvas.bottom),
  };
  if (area.right - area.left > WIDEST) {
    throw new Error('That is too wide to review at once. Zoom in, best to one or two game screens.');
  }

  return area;
}

export const listOf = ({ left, top, right, bottom }) => [left, top, right, bottom].join();

export const notesOf = (places, { left, top }) =>
  places.map(({ area, wrong, fix }) => ({ words: wrong, fix, box: [area[0] + left, area[1] + top, area[2] + left, area[3] + top] }));

export function countOf({ length }) {
  if (length === 0) {
    return 'Reviewed: nothing to fix here.';
  }

  return `Reviewed: ${length} ${length === 1 ? 'note' : 'notes'} to fix.`;
}
