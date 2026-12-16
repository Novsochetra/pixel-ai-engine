import { UploadButton } from '@/animate/UploadButton';
import { Picker } from '@/components/picker/Picker';
import { PixelImage } from '@/library/PixelImage';
import type { PictureChoice, PixelizeOptions } from './pixelize-client';
import { ACCEPTED_PICTURES } from './pixelize-form';
import type { PixelizeForm } from './use-pixelize-form';

interface PictureFieldProps {
  form: PixelizeForm;
  options: PixelizeOptions;
  pictures: readonly PictureChoice[];
  picture: string;
}

// The picture to pixelize: one added before, or a PNG, JPEG or WebP added now and chosen at once.
export function PictureField({ form, options, pictures, picture }: PictureFieldProps) {
  const chosen = pictures.find((entry) => entry.value === picture);

  return (
    <div className="form-field">
      {pictures.length ? (
        <Picker
          label="Picture"
          value={picture}
          options={pictures}
          isStacked
          onChange={(value) => form.change({ picture: value })}
        />
      ) : (
        <>
          <span className="form-field__label">Picture</span>
          <p className="form-note">
            No picture yet. Add one made in Krea, ChatGPT or anywhere else.
          </p>
        </>
      )}
      {chosen ? (
        <span className="source-preview pixel-art">
          <PixelImage key={chosen.src} src={chosen.src} alt={chosen.label} />
        </span>
      ) : null}
      <UploadButton
        upload={form.add}
        limits={options}
        accept={ACCEPTED_PICTURES}
        label="Add a picture"
        fileLabel="Picture to add"
      />
    </div>
  );
}
