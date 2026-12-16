import type { Facing, FormOptions, GenerateBody, LoraChoice } from './create-client';

export type CreateValues = GenerateBody;

export const STANDING = 'standing';

export const modelFor = (loras: readonly LoraChoice[], value: string, fallback: string) =>
  loras.find((lora) => lora.value === value)?.model ?? fallback;

// The newest create LoRA draws by default, on the model it learnt on (the base model); with none
// trained yet, the server's default model draws.
export function defaultValues(
  options: FormOptions,
  createLoras: readonly LoraChoice[],
): CreateValues {
  const { defaults } = options;
  const drawWith = createLoras[0]?.value ?? '';

  return {
    prompt: '',
    pose: '',
    facing: defaults.facing,
    characters: options.characters.default,
    sprite: defaults.sprite,
    palette: defaults.palette,
    colours: options.colours.default,
    drawWith,
    drawingModel: modelFor(createLoras, drawWith, defaults.model),
    reference: '',
  };
}

// A LoRA from before side views names none and learnt the front only.
const hasLearnt = (lora: LoraChoice, facing: Facing) => (lora.views ?? ['front']).includes(facing);

export const drawChoices = (loras: readonly LoraChoice[], facing: Facing) =>
  loras.filter((lora) => hasLearnt(lora, facing));

// The same refusals as the server's, said before Generate rather than after it.
export function drawWithNote(
  { facing }: Pick<CreateValues, 'facing'>,
  loras: readonly LoraChoice[],
) {
  if (facing === 'side' && drawChoices(loras, 'side').length === 0) {
    return 'No create LoRA has learnt side views yet, so a side view is drawn with none.';
  }

  return null;
}

// Create draws the character only; Rotate turns it afterwards. The server would turn it here
// too when given a rotate LoRA, so the form never sends one.
export const facingNote = (facing: Facing) =>
  facing === 'side'
    ? 'Drawn from the side, facing right. The left is its mirror.'
    : 'Drawn from the front. Turn it on Rotate once you like it.';

// Create allows up to 64 and Pixelize up to 256; each form keeps the steps within its own range.
const COLOUR_STEPS = [2, 4, 8, 12, 16, 24, 32, 48, 64, 96, 128, 192, 256];

// A few common counts, as a menu: stepping one by one up to 64 would take too many taps.
export const colourChoices = ({ min, max }: FormOptions['colours']) =>
  COLOUR_STEPS.filter((count) => count >= min && count <= max).map((count) => ({
    value: String(count),
    label: `${count} colours`,
  }));

export const isReady = (values: CreateValues) => values.prompt.trim() !== '';

// A choice the form shows as off, or a LoRA that never learnt this view, is sent as none, so the
// server never refuses it.
export function createBody(values: CreateValues, loras: readonly LoraChoice[]): GenerateBody {
  const canDraw =
    drawWithNote(values, loras) === null &&
    drawChoices(loras, values.facing).some((lora) => lora.value === values.drawWith);

  return {
    ...values,
    prompt: values.prompt.trim(),
    pose: values.pose.trim(),
    drawWith: canDraw ? values.drawWith : '',
  };
}
