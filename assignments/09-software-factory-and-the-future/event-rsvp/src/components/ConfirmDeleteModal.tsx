import { useState } from 'react';
import { Trash2, AlertTriangle, X } from 'lucide-react';

interface ConfirmDeleteModalProps {
  title: string;
  message: string;
  onConfirm: () => Promise<void> | void;
  onCancel: () => void;
}

export default function ConfirmDeleteModal({
  title,
  message,
  onConfirm,
  onCancel,
}: ConfirmDeleteModalProps) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  const confirm = async () => {
    setBusy(true);
    setError('');
    try {
      await onConfirm();
    } catch {
      setError('Could not delete. Please try again.');
      setBusy(false);
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-stone-900/50 p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="delete-modal-title"
    >
      <div className="card w-full max-w-md p-6">
        <div className="flex items-start justify-between">
          <div className="flex items-center gap-3">
            <span className="flex h-10 w-10 items-center justify-center rounded-full bg-red-100">
              <AlertTriangle className="h-5 w-5 text-red-600" aria-hidden />
            </span>
            <h2 id="delete-modal-title" className="font-display text-lg font-semibold text-stone-900">
              {title}
            </h2>
          </div>
          <button
            onClick={onCancel}
            className="rounded p-1 text-stone-400 hover:text-stone-600"
            aria-label="Cancel"
          >
            <X className="h-5 w-5" aria-hidden />
          </button>
        </div>
        <p className="mt-3 text-sm leading-relaxed text-stone-600">{message}</p>
        {error && <p className="mt-3 text-sm text-red-600">{error}</p>}
        <div className="mt-5 flex justify-end gap-3">
          <button className="btn-secondary" onClick={onCancel} disabled={busy}>
            Cancel
          </button>
          <button className="btn-danger" onClick={confirm} disabled={busy}>
            <Trash2 className="h-4 w-4" aria-hidden />
            {busy ? 'Deleting…' : 'Delete'}
          </button>
        </div>
      </div>
    </div>
  );
}
