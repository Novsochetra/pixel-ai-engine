import { useRef } from 'react';
import { Icon } from '@/components/icons';
import { FormError } from '@/create/FormError';
import type { UploadLimits } from './animate-client';

const megabytes = (bytes: number) => Math.round(bytes / 1_000_000);

// Any upload the button can send: Animate's PNG of a sprite, or a picture to pixelize.
interface Uploading {
  mutate: (file: File) => void;
  isPending: boolean;
  error: Error | null;
  reset: () => void;
}

interface UploadButtonProps {
  upload: Uploading;
  limits: UploadLimits;
  accept?: string;
  label?: string;
  fileLabel?: string;
}

type PickerProps = Required<Omit<UploadButtonProps, 'limits'>>;

// The file picker hides behind a real button, so it looks and focuses like the others.
function FileButton({ upload, accept, label, fileLabel }: PickerProps) {
  const input = useRef<HTMLInputElement>(null);

  function send(files: FileList | null) {
    const file = files?.[0];

    if (file) {
      upload.mutate(file);
    }

    input.current!.value = '';
  }

  return (
    <>
      <input
        className="visually-hidden"
        ref={input}
        type="file"
        accept={accept}
        tabIndex={-1}
        aria-label={fileLabel}
        onChange={(event) => send(event.target.files)}
      />
      <button
        className="pill-button pill-button--tinted"
        type="button"
        disabled={upload.isPending}
        onClick={() => input.current!.click()}
      >
        <Icon name="upload" />
        {upload.isPending ? 'Uploading…' : label}
      </button>
    </>
  );
}

export function UploadButton({
  upload,
  limits,
  accept = 'image/png',
  label = 'Upload a PNG',
  fileLabel = 'PNG to upload',
}: UploadButtonProps) {
  return (
    <div className="upload-field">
      <FileButton upload={upload} accept={accept} label={label} fileLabel={fileLabel} />
      <p className="form-note">
        At most {limits.largestUpload} pixels a side and {megabytes(limits.uploadLimit)} MB.
      </p>
      {upload.error ? <FormError message={upload.error.message} onClose={upload.reset} /> : null}
    </div>
  );
}
