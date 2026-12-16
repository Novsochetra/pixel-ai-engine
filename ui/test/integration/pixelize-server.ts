import { vi } from 'vitest';
import type { PictureChoice, Pixelized, PixelizeOptions } from '@/pixelize/pixelize-client';
import { NO_JOB } from './render-app';

export const OPTIONS: PixelizeOptions = {
  palettes: [
    { value: 'none', label: 'None' },
    { value: 'pico-8', label: 'PICO-8 (16)' },
  ],
  colours: { min: 2, max: 256, default: 64 },
  widths: [
    { value: 'auto', label: 'Its own pixels' },
    { value: '128', label: '128 pixels wide' },
  ],
  backgrounds: [
    { value: 'keep', label: 'Keep' },
    { value: 'clear', label: 'Transparent' },
  ],
  largestUpload: 4096,
  uploadLimit: 20_000_000,
  defaults: { colours: 64, palette: 'none', width: 'auto', background: 'keep' },
};

const picture = (name: string): PictureChoice => ({
  value: `20261216-100000-${name}.png`,
  label: name,
  src: `/api/files/pictures/20261216-100000-${name}.png`,
});

export const TEMPLE = picture('temple');
export const SLIME = picture('slime');

export function made(folder: string, name: string): Pixelized {
  return {
    folder,
    picture: `20261216-100000-${name}.png`,
    createdAt: '2026-12-16T10:00:05',
    width: 225,
    height: 230,
    colours: 64,
    pixel: 4.5,
    settings: { width: null, palette: 'none', colours: 64, clear: false },
    palette: 'None',
    pictures: [
      { label: 'Pixel art', src: `/api/files/pixelized/${folder}/pixel.png` },
      { label: 'Original', src: `/api/files/pixelized/${folder}/original.png` },
    ],
  };
}

interface PixelizeState {
  pictures: PictureChoice[];
  pixelized: Pixelized[];
  refusal?: string;
}

const json = (body: object, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } });

const GETS: Record<string, (state: PixelizeState) => object> = {
  '/api/jobs/current': () => NO_JOB,
  '/api/pixelize/options': () => OPTIONS,
  '/api/pixelize/pictures': (state) => ({ pictures: state.pictures }),
  '/api/pixelized': (state) => ({ pixelized: state.pixelized }),
};

function post(state: PixelizeState, path: string, body: BodyInit | null | undefined) {
  if (path === '/api/pixelize/pictures') {
    state.pictures = [SLIME, ...state.pictures];

    return json({ picture: SLIME });
  }

  if (path === '/api/pixelized/trash') {
    const { folder } = JSON.parse(String(body));
    state.pixelized = state.pixelized.filter((entry) => entry.folder !== folder);

    return json({ folder, trashed: folder });
  }

  if (state.refusal) {
    return json({ detail: state.refusal }, 400);
  }

  const { picture: chosen } = JSON.parse(String(body));
  const result = made(
    `${chosen.replace(/\.png$/, '')}-new`,
    chosen.replace(/^\d+-\d+-|\.png$/g, ''),
  );
  state.pixelized = [result, ...state.pixelized];

  return json({ pixelized: result });
}

// The Pixelize API with a state the test can change: the pictures, the results, a refusal.
export function pixelizeServer(state: PixelizeState) {
  return vi.fn(async (url: string, init?: RequestInit) => {
    const path = url.split('?')[0]!;

    if (init?.method === 'POST') {
      return post(state, path, init.body);
    }

    const answer = GETS[path];

    return answer ? json(answer(state)) : json({}, 404);
  });
}

export const startState = (): PixelizeState => ({
  pictures: [TEMPLE],
  pixelized: [made('20261215-090000-chest', 'chest')],
});

export function postedBodies(server: ReturnType<typeof pixelizeServer>) {
  return server.mock.calls
    .filter(([url, init]) => url === '/api/pixelize' && init?.method === 'POST')
    .map(([, init]) => JSON.parse(String(init!.body)));
}
