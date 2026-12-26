import { fittedSize } from './facts.js';

export const addressOf = (art) => `/api/agents/picture?art=${art.id}&drawn=${art.drawn}`;

// The same image element stays while its art changes, so a card never blinks.
export function showArt(image, art, frame) {
  image.hidden = !art.width;
  if (image.hidden) {
    return;
  }

  const { width, height } = fittedSize(art, frame);
  image.style.inlineSize = `${width}px`;
  image.style.blockSize = `${height}px`;
  if (image.getAttribute('src') !== addressOf(art)) {
    image.src = addressOf(art);
  }
}
