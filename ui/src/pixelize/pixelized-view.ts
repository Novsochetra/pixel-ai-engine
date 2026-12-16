import { dateText, dayText, type Fact, type LibraryItem } from '@/library/library-view';
import type { Pixelized } from './pixelize-client';

const STAMP = /^\d{8}-\d{6}-/;

// A picture keeps the name it was added with, after the time it was added, with its words apart.
export const pictureName = (picture: string) =>
  picture
    .replace(/\.png$/, '')
    .replace(STAMP, '')
    .replaceAll('-', ' ');

export const sizeText = ({ width, height }: Pixelized) => `${width} × ${height}`;

export function pixelText({ pixel }: Pixelized) {
  return pixel === null
    ? 'None of its own, so cut to the width'
    : `Its own, about ${pixel.toFixed(1)} picture pixels each`;
}

export const tileText = (made: Pixelized) =>
  `${dayText(made.createdAt)} · ${sizeText(made)} · ${made.colours} colours`;

function facts(made: Pixelized): Fact[] {
  return [
    { label: 'Made', value: dateText(made.createdAt) },
    { label: 'Picture', value: pictureName(made.picture) },
    { label: 'Size', value: `${sizeText(made)} pixels` },
    { label: 'Pixels', value: pixelText(made) },
    { label: 'Colours', value: String(made.colours) },
    { label: 'Palette', value: made.palette },
    { label: 'Background', value: made.settings.clear ? 'Made transparent' : 'Kept' },
  ];
}

// A result opens in the same viewer as the library's pictures: the pixel art, then the original.
export function pixelizedItem(made: Pixelized): LibraryItem {
  const title = pictureName(made.picture);

  return {
    key: made.folder,
    title,
    subtitle: tileText(made),
    pictures: made.pictures,
    character: null,
    facts: facts(made),
    made: { kind: 'pixelized', folder: made.folder, title, count: null },
  };
}
