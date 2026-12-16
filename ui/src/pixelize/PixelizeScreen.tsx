import { FormError } from '@/create/FormError';
import { JobButton } from '@/jobs/JobButton';
import { ScreenFrame } from '@/layout/ScreenFrame';
import { NARROW, useMediaQuery } from '@/layout/use-media-query';
import { MadeLayer } from '@/made/MadeLayer';
import { useMadeView } from '@/made/use-made-view';
import { PixelizedGallery } from './PixelizedGallery';
import { PixelizeInspector } from './PixelizeInspector';
import { usePixelized } from './use-pixelize';
import { usePixelizeScreen } from './use-pixelize-screen';
import '@/animate/animate.css';
import '@/create/create.css';
import '@/library/library.css';

// Pictures made into real pixel art, newest first; the inspector holds the picture and settings.
export function PixelizeScreen() {
  const screen = usePixelizeScreen();
  const pixelized = usePixelized();
  const isNarrow = useMediaQuery(NARROW);
  const made = useMadeView();

  const error = screen.error ? (
    <FormError message={screen.error} onClose={screen.closeError} />
  ) : null;

  // A phone's form is a sheet that is closed when Pixelize is pressed, so the error shows on top.
  const inspector = (
    <PixelizeInspector
      form={screen.form}
      problem={screen.problem}
      error={isNarrow ? null : error}
    />
  );
  const pixelize = (
    <JobButton label="Pixelize" workingLabel="Pixelizing…" {...screen.button} onRun={screen.run} />
  );

  return (
    <ScreenFrame title="Pixelize" actions={pixelize} inspector={inspector}>
      <div className="create-body">
        {isNarrow ? error : null}
        <PixelizedGallery query={pixelized} onOpen={made.open} onDelete={made.ask} />
      </div>
      <MadeLayer view={made} />
    </ScreenFrame>
  );
}
