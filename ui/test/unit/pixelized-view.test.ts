import { describe, expect, it } from 'vitest';
import { pictureName, pixelizedItem, pixelText } from '@/pixelize/pixelized-view';
import { made } from '../integration/pixelize-server';

describe('a pixelized result', () => {
  it('is named after its picture, without the time it was added', () => {
    expect(pictureName('20261216-100000-pixel-art-adventurer.png')).toBe('pixel art adventurer');
  });

  it('opens on the pixel art, then the original, and is deleted as a pixelized folder', () => {
    const item = pixelizedItem(made('20261216-100000-temple', 'temple'));

    expect(item.title).toBe('temple');
    expect(item.pictures.map((picture) => picture.label)).toEqual(['Pixel art', 'Original']);
    expect(item.made).toEqual({
      kind: 'pixelized',
      folder: '20261216-100000-temple',
      title: 'temple',
      count: null,
    });
    expect(item.facts.find((fact) => fact.label === 'Size')?.value).toBe('225 × 230 pixels');
  });

  it('says whether it kept the picture’s own pixels or cut it to a width', () => {
    const result = made('photo', 'photo');

    expect(pixelText(result)).toBe('Its own, about 4.5 picture pixels each');
    expect(pixelText({ ...result, pixel: null })).toBe('None of its own, so cut to the width');
  });
});
