import { useState } from 'react';
import { defaultValues, type PixelizeValues } from './pixelize-form';
import { useAddPicture, usePictures, usePixelizeOptions } from './use-pixelize';

type Changes = Partial<PixelizeValues>;

// Only what the person changed is kept; the rest follows the server's defaults once they load.
export function usePixelizeForm() {
  const options = usePixelizeOptions();
  const pictures = usePictures();
  const [changes, setChanges] = useState<Changes>({});
  const change = (next: Changes) => setChanges((current) => ({ ...current, ...next }));
  const add = useAddPicture((picture) => change({ picture: picture.value }));

  const queries = [options, pictures];
  const isLoaded = options.data && pictures.data;
  const values = isLoaded
    ? { ...defaultValues(options.data!, pictures.data!.pictures), ...changes }
    : null;

  return {
    options: options.data,
    pictures: pictures.data?.pictures ?? [],
    values,
    add,
    change,
    error: queries.find((query) => query.isError)?.error ?? null,
    retry: () => queries.forEach((query) => query.isError && query.refetch()),
  };
}

export type PixelizeForm = ReturnType<typeof usePixelizeForm>;
