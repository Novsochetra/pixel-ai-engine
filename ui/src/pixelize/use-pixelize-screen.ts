import { usePrimaryShortcut } from '@/create/use-primary-shortcut';
import { formProblem } from './pixelize-form';
import { usePixelize } from './use-pixelize';
import { usePixelizeForm } from './use-pixelize-form';

// Pixelize answers in a second or two, so it runs at once rather than as a job.
export function usePixelizeScreen() {
  const form = usePixelizeForm();
  const pixelize = usePixelize();
  const problem = form.values ? formProblem(form.values) : null;
  const notReady = form.values ? problem : 'The form is still loading.';

  const run = () => {
    if (form.values && notReady === null && !pixelize.isPending) {
      pixelize.mutate(form.values);
    }
  };

  usePrimaryShortcut(run);

  return {
    form,
    problem,
    run,
    button: { notReady, isBusy: false, isStarting: pixelize.isPending },
    error: pixelize.error?.message ?? null,
    closeError: pixelize.reset,
  };
}
