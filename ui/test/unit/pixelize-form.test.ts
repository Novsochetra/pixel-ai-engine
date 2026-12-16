import { describe, expect, it } from 'vitest';
import { defaultValues, formProblem, pixelizeText } from '@/pixelize/pixelize-form';
import { OPTIONS, SLIME, TEMPLE } from '../integration/pixelize-server';

describe('the pixelize form', () => {
  it('starts on the newest picture with the server’s defaults', () => {
    expect(defaultValues(OPTIONS, [SLIME, TEMPLE])).toEqual({
      picture: SLIME.value,
      colours: 64,
      palette: 'none',
      width: 'auto',
      background: 'keep',
    });
  });

  it('asks for a picture when there is none', () => {
    expect(formProblem(defaultValues(OPTIONS, []))).toBe('Add a picture to pixelize.');
    expect(formProblem(defaultValues(OPTIONS, [TEMPLE]))).toBeNull();
  });

  it('says what Pixelize will make', () => {
    const values = defaultValues(OPTIONS, [TEMPLE]);

    expect(pixelizeText(values, OPTIONS)).toBe(
      'Rebuilds the picture on its own pixels, with at most 64 colours.',
    );
    expect(
      pixelizeText(
        { ...values, width: '128', palette: 'pico-8', colours: 12, background: 'clear' },
        OPTIONS,
      ),
    ).toBe(
      'Makes the picture 128 pixels wide, in PICO-8 (16) colours, at most 12, and clears the background.',
    );
  });
});
