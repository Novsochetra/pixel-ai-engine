import { cleanup, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { pixelizeServer, postedBodies, SLIME, startState, TEMPLE } from './pixelize-server';
import { renderApp } from './render-app';

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const inspector = () => screen.getByRole('complementary', { name: 'Inspector' });

const field = (label: string | RegExp) => within(inspector()).getByLabelText(label);

const pixelizeButton = () => screen.getByRole('button', { name: /^(Pixelize|Pixelizing…)$/ });

const titles = () =>
  [...screen.getByRole('list', { name: 'Pixelized pictures' }).querySelectorAll('.made-tile')].map(
    (tile) => tile.querySelector('.made-tile__title')!.textContent,
  );

const openSheet = () =>
  screen.getAllByRole('dialog', { hidden: true }).find((dialog) => dialog.hasAttribute('open'))!;

async function formLoaded() {
  await within(inspector()).findByLabelText('Max colours');
}

describe('the pixelize screen', () => {
  it('pixelizes the chosen picture with its settings and shows the result first', async () => {
    const server = pixelizeServer(startState());
    renderApp('/pixelize', server);
    await formLoaded();

    await userEvent.selectOptions(field('Palette'), 'pico-8');
    await userEvent.selectOptions(field('Max colours'), '16');
    await userEvent.selectOptions(field('Width'), '128');
    await userEvent.click(within(inspector()).getByRole('button', { name: 'Transparent' }));
    expect(within(inspector()).getByText(/128 pixels wide, in PICO-8 \(16\) colours/)).toBeTruthy();
    await userEvent.click(pixelizeButton());

    await vi.waitFor(() => expect(postedBodies(server)).toHaveLength(1));
    expect(postedBodies(server)[0]).toEqual({
      picture: TEMPLE.value,
      palette: 'pico-8',
      colours: 16,
      width: '128',
      background: 'clear',
    });
    await vi.waitFor(() => expect(titles()).toEqual(['temple', 'chest']));
  });

  it('chooses a picture as soon as it is added, and offers PNG, JPEG and WebP', async () => {
    const server = pixelizeServer(startState());
    renderApp('/pixelize', server);
    await formLoaded();

    const input = field('Picture to add') as HTMLInputElement;
    expect(input.accept).toBe('image/png,image/jpeg,image/webp');
    await userEvent.upload(input, new File(['webp'], 'slime.webp', { type: 'image/webp' }));

    await vi.waitFor(() =>
      expect((field(/^Picture$/) as HTMLSelectElement).value).toBe(SLIME.value),
    );
    await userEvent.keyboard('{Meta>}{Enter}{/Meta}');
    await vi.waitFor(() => expect(postedBodies(server)[0]?.picture).toBe(SLIME.value));
  });

  it('asks for a picture before it can pixelize', async () => {
    renderApp('/pixelize', pixelizeServer({ pictures: [], pixelized: [] }));
    await formLoaded();

    expect(within(inspector()).getByText('Add a picture to pixelize.')).toBeTruthy();
    expect(pixelizeButton()).toHaveProperty('disabled', true);
    expect(screen.getByText('Nothing pixelized yet')).toBeTruthy();
  });

  it('shows the server’s reason when it refuses', async () => {
    renderApp(
      '/pixelize',
      pixelizeServer({ ...startState(), refusal: 'Choose a picture, or add one.' }),
    );
    await formLoaded();

    await userEvent.click(pixelizeButton());

    expect((await screen.findByRole('alert')).textContent).toContain(
      'Choose a picture, or add one.',
    );
  });

  it('opens a result with its pixel art and original, and deletes it after asking', async () => {
    const server = pixelizeServer(startState());
    renderApp('/pixelize', server);

    const list = await screen.findByRole('list', { name: 'Pixelized pictures' });
    await userEvent.click(list.querySelector<HTMLElement>('.made-tile__open')!);

    const views = within(openSheet()).getByRole('group', { name: 'Views' });
    expect(
      within(views)
        .getAllByRole('button')
        .map((view) => view.title),
    ).toEqual(['Pixel art', 'Original']);
    await userEvent.click(within(openSheet()).getByRole('button', { name: 'Delete' }));
    expect(within(openSheet()).getByText(/the pixel art of “chest” and its copy/)).toBeTruthy();
    await userEvent.click(within(openSheet()).getByRole('button', { name: 'Delete' }));

    expect(await screen.findByText('Deleted “chest”.')).toBeTruthy();
    expect(screen.getByText('Nothing pixelized yet')).toBeTruthy();
  });
});
