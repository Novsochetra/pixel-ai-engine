import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  fetchPictures,
  fetchPixelized,
  fetchPixelizeOptions,
  postPicture,
  postPixelize,
  type PictureChoice,
  type Pixelized,
} from './pixelize-client';

const PICTURES = ['pixelize', 'pictures'];
const MADE = ['pixelize', 'made'];

export const usePixelizeOptions = () =>
  useQuery({
    queryKey: ['pixelize', 'options'],
    queryFn: fetchPixelizeOptions,
    staleTime: Infinity,
  });

export const usePictures = () => useQuery({ queryKey: PICTURES, queryFn: fetchPictures });

export const usePixelized = () => useQuery({ queryKey: MADE, queryFn: fetchPixelized });

// A new picture shows in the list and is chosen at once, before the list is read again.
export function useAddPicture(onAdded: (picture: PictureChoice) => void) {
  const client = useQueryClient();

  return useMutation({
    mutationFn: postPicture,

    onSuccess: (picture) => {
      client.setQueryData<{ pictures: PictureChoice[] }>(PICTURES, (list) => ({
        pictures: [picture, ...(list?.pictures ?? [])],
      }));
      onAdded(picture);
      client.invalidateQueries({ queryKey: PICTURES });
    },
  });
}

// The result is put first in the gallery as soon as the server answers.
export function usePixelize() {
  const client = useQueryClient();

  return useMutation({
    mutationFn: postPixelize,

    onSuccess: (made) => {
      client.setQueryData<{ pixelized: Pixelized[] }>(MADE, (list) => ({
        pixelized: [made, ...(list?.pixelized ?? [])],
      }));
      client.invalidateQueries({ queryKey: MADE });
    },
  });
}
