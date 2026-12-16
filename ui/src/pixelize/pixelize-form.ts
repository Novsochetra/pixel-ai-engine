import type { Choice } from '@/create/create-client';
import type { PictureChoice, PixelizeBody, PixelizeOptions } from './pixelize-client';

export type PixelizeValues = PixelizeBody;

export const ACCEPTED_PICTURES = 'image/png,image/jpeg,image/webp';

export function defaultValues(
  options: PixelizeOptions,
  pictures: readonly PictureChoice[],
): PixelizeValues {
  return { picture: pictures[0]?.value ?? '', ...options.defaults };
}

export function formProblem(values: PixelizeValues): string | null {
  return values.picture ? null : 'Add a picture to pixelize.';
}

const labelOf = (choices: readonly Choice[], value: string) =>
  choices.find((choice) => choice.value === value)?.label ?? value;

function sizeText(values: PixelizeValues) {
  return values.width === 'auto'
    ? 'Rebuilds the picture on its own pixels'
    : `Makes the picture ${values.width} pixels wide`;
}

function coloursText(values: PixelizeValues, options: PixelizeOptions) {
  return values.palette === 'none'
    ? `with at most ${values.colours} colours`
    : `in ${labelOf(options.palettes, values.palette)} colours, at most ${values.colours}`;
}

// What Pixelize will make, said before it is pressed.
export function pixelizeText(values: PixelizeValues, options: PixelizeOptions) {
  const background = values.background === 'clear' ? ', and clears the background' : '';

  return `${sizeText(values)}, ${coloursText(values, options)}${background}.`;
}
