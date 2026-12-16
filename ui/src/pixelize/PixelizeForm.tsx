import { Picker } from '@/components/picker/Picker';
import { Segmented } from '@/components/segmented/Segmented';
import { colourChoices } from '@/create/create-form';
import type { PixelizeOptions } from './pixelize-client';
import { pixelizeText, type PixelizeValues } from './pixelize-form';
import { PictureField } from './PictureField';
import type { PixelizeForm as Form } from './use-pixelize-form';

interface FieldsProps {
  form: Form;
  options: PixelizeOptions;
  values: PixelizeValues;
}

function ColourFields({ form, options, values }: FieldsProps) {
  return (
    <fieldset className="form-group">
      <legend className="form-group__title">Colours</legend>
      <Picker
        label="Palette"
        value={values.palette}
        options={options.palettes}
        isStacked
        onChange={(palette) => form.change({ palette })}
      />
      <Picker
        label="Max colours"
        value={String(values.colours)}
        options={colourChoices(options.colours)}
        isStacked
        onChange={(colours) => form.change({ colours: Number(colours) })}
      />
    </fieldset>
  );
}

function SizeFields({ form, options, values }: FieldsProps) {
  return (
    <fieldset className="form-group">
      <legend className="form-group__title">Size</legend>
      <Picker
        label="Width"
        value={values.width}
        options={options.widths}
        isStacked
        onChange={(width) => form.change({ width })}
      />
      <p className="form-note">
        AI pixel art has pixels of its own. A photo or painting has none: give it a width.
      </p>
      <div className="form-field">
        <span className="form-field__label" aria-hidden="true">
          Background
        </span>
        <Segmented
          label="Background"
          options={options.backgrounds}
          value={values.background}
          onChange={(background) => form.change({ background })}
        />
      </div>
    </fieldset>
  );
}

// The inspector's form: the picture, its colours, then its size and background. Its last line
// says what is missing before Pixelize, or what Pixelize will make.
export function PixelizeForm(props: FieldsProps & { problem: string | null }) {
  const { form, options, values, problem } = props;

  return (
    <form
      className="create-form"
      aria-label="Pixelize a picture"
      onSubmit={(event) => event.preventDefault()}
    >
      <PictureField
        form={form}
        options={options}
        pictures={form.pictures}
        picture={values.picture}
      />
      <ColourFields form={form} options={options} values={values} />
      <SizeFields form={form} options={options} values={values} />
      <p className="form-note" aria-live="polite">
        {problem ?? pixelizeText(values, options)}
      </p>
    </form>
  );
}
