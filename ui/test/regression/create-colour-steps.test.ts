import { describe, expect, it } from 'vitest';
import { colourChoices } from '@/create/create-form';

describe('colour steps', () => {
  it('stop at 64 on Create when Pixelize goes on to 256', () => {
    // Regression guard: the steps grew to 256 for Pixelize, and Create's menu must not grow with them.
    const create = colourChoices({ min: 2, max: 64, default: 32 }).map((choice) => choice.value);
    const pixelize = colourChoices({ min: 2, max: 256, default: 64 }).map((choice) => choice.value);

    expect(create.at(-1)).toBe('64');
    expect(create).toHaveLength(9);
    expect(pixelize.slice(-4)).toEqual(['96', '128', '192', '256']);
  });
});
