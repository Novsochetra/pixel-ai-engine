import { getJson, postFile, postJson } from '@/api/read-json';
import type { UploadLimits } from '@/animate/animate-client';
import type { Choice } from '@/create/create-client';
import type { Picture } from '@/library/library-client';

export interface PixelizeOptions extends UploadLimits {
  palettes: Choice[];
  colours: { min: number; max: number; default: number };
  widths: Choice[];
  backgrounds: Choice[];
  defaults: { colours: number; palette: string; width: string; background: string };
}

export interface PictureChoice extends Choice {
  src: string;
}

export interface PixelizeSettings {
  width: number | null;
  palette: string;
  colours: number;
  clear: boolean;
}

export interface Pixelized {
  folder: string;
  picture: string;
  createdAt: string;
  width: number;
  height: number;
  colours: number;
  // The size of the picture's own pixels, or null when it had none and was cut to a width.
  pixel: number | null;
  settings: PixelizeSettings;
  // The palette's name for people, such as PICO-8 (16).
  palette: string;
  pictures: Picture[];
}

export interface PixelizeBody {
  picture: string;
  colours: number;
  palette: string;
  width: string;
  background: string;
}

export const fetchPixelizeOptions = () => getJson<PixelizeOptions>('/api/pixelize/options');

export const fetchPictures = () => getJson<{ pictures: PictureChoice[] }>('/api/pixelize/pictures');

export const fetchPixelized = () => getJson<{ pixelized: Pixelized[] }>('/api/pixelized');

export const postPicture = (file: File) =>
  postFile<{ picture: PictureChoice }>(
    `/api/pixelize/pictures?name=${encodeURIComponent(file.name)}`,
    file,
  ).then((reply) => reply.picture);

export const postPixelize = (body: PixelizeBody) =>
  postJson<{ pixelized: Pixelized }>('/api/pixelize', body).then((reply) => reply.pixelized);
