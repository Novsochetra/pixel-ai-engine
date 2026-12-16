import type { ReactNode } from 'react';
import { Progress } from '@/components/progress/Progress';
import { PixelizeForm } from './PixelizeForm';
import type { PixelizeForm as Form } from './use-pixelize-form';

interface InspectorProps {
  form: Form;
  problem: string | null;
  error: ReactNode;
}

// The form, with the server's last refusal above it so it is read before the fields.
export function PixelizeInspector({ form, problem, error }: InspectorProps) {
  if (form.error) {
    return (
      <div className="create-inspector-state">
        <p className="inspector-note">The form did not load. {form.error.message}</p>
        <button className="pill-button pill-button--glass" type="button" onClick={form.retry}>
          Try again
        </button>
      </div>
    );
  }

  if (!form.values || !form.options) {
    return (
      <div className="create-inspector-state">
        <Progress value={null} label="Loading the form" />
      </div>
    );
  }

  return (
    <>
      {error}
      <PixelizeForm form={form} options={form.options} values={form.values} problem={problem} />
    </>
  );
}
