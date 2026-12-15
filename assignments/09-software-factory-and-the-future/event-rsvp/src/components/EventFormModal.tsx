import { useState } from 'react';
import Modal from './Modal';
import { createEvent, updateEvent, friendlyError, type EventRow, type EventInput } from '@/lib/events';

type Props = {
  open: boolean;
  onClose: () => void;
  onSaved: () => void;
  event?: EventRow | null;
};

type FormState = {
  title: string;
  description: string;
  starts_at: string;
  location: string;
  capacity: string;
};

const emptyForm: FormState = {
  title: '',
  description: '',
  starts_at: '',
  location: '',
  capacity: '20',
};

function toInputState(event: EventRow | null | undefined): FormState {
  if (!event) return emptyForm;
  const d = new Date(event.starts_at);
  const pad = (n: number) => String(n).padStart(2, '0');
  return {
    title: event.title,
    description: event.description,
    starts_at: `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`,
    location: event.location,
    capacity: String(event.capacity),
  };
}

export default function EventFormModal({ open, onClose, onSaved, event }: Props) {
  const editing = Boolean(event);
  const [form, setForm] = useState<FormState>(() => toInputState(event));
  const [fieldErrors, setFieldErrors] = useState<Partial<Record<keyof FormState, string>>>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const set = (key: keyof FormState, value: string) => {
    setForm((f) => ({ ...f, [key]: value }));
    setFieldErrors((e) => ({ ...e, [key]: undefined }));
    setFormError(null);
  };

  const validate = (): boolean => {
    const errors: Partial<Record<keyof FormState, string>> = {};
    if (!form.title.trim()) errors.title = 'Please give the event a title.';
    if (!form.starts_at) errors.starts_at = 'Please pick a date and time.';
    else if (isNaN(new Date(form.starts_at).getTime())) {
      errors.starts_at = 'That date does not look right.';
    }
    if (!form.location.trim()) errors.location = 'Please add a location.';
    const capacity = Number(form.capacity);
    if (!form.capacity.trim()) errors.capacity = 'Please set a capacity.';
    else if (!Number.isInteger(capacity) || capacity < 1) errors.capacity = 'Capacity must be a whole number of at least 1.';

    setFieldErrors(errors);
    return Object.keys(errors).length === 0;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError(null);
    if (!validate()) return;
    setSaving(true);
    const input: EventInput = {
      title: form.title.trim(),
      description: form.description.trim(),
      starts_at: new Date(form.starts_at).toISOString(),
      location: form.location.trim(),
      capacity: Number(form.capacity),
    };
    try {
      if (editing && event) {
        await updateEvent(event.id, input);
      } else {
        await createEvent(input);
      }
      onSaved();
      onClose();
    } catch (err) {
      setFormError(friendlyError(err));
    } finally {
      setSaving(false);
    }
  };

  const inputClass = (hasError?: string) =>
    `w-full rounded-lg border px-3.5 py-2.5 text-sm text-stone-900 placeholder:text-stone-400 outline-none transition-colors focus:ring-2 focus:ring-emerald-500/30 focus:border-emerald-500 ${
      hasError ? 'border-red-400 bg-red-50/40' : 'border-stone-300 bg-white'
    }`;

  return (
    <Modal open={open} onClose={onClose} title={editing ? 'Edit event' : 'Create event'}>
      <form onSubmit={handleSubmit} className="space-y-4" noValidate>
        <div>
          <label htmlFor="ev-title" className="block text-sm font-medium text-stone-700 mb-1.5">Title</label>
          <input
            id="ev-title"
            type="text"
            value={form.title}
            onChange={(e) => set('title', e.target.value)}
            placeholder="Spring networking night"
            className={inputClass(fieldErrors.title)}
          />
          {fieldErrors.title && <p className="mt-1 text-xs text-red-600">{fieldErrors.title}</p>}
        </div>

        <div>
          <label htmlFor="ev-desc" className="block text-sm font-medium text-stone-700 mb-1.5">
            Description <span className="text-stone-400 font-normal">(optional)</span>
          </label>
          <textarea
            id="ev-desc"
            rows={3}
            value={form.description}
            onChange={(e) => set('description', e.target.value)}
            placeholder="What should attendees know?"
            className={inputClass()}
          />
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label htmlFor="ev-date" className="block text-sm font-medium text-stone-700 mb-1.5">Date &amp; time</label>
            <input
              id="ev-date"
              type="datetime-local"
              value={form.starts_at}
              onChange={(e) => set('starts_at', e.target.value)}
              className={inputClass(fieldErrors.starts_at)}
            />
            {fieldErrors.starts_at && <p className="mt-1 text-xs text-red-600">{fieldErrors.starts_at}</p>}
          </div>
          <div>
            <label htmlFor="ev-capacity" className="block text-sm font-medium text-stone-700 mb-1.5">Capacity</label>
            <input
              id="ev-capacity"
              type="number"
              min={1}
              step={1}
              value={form.capacity}
              onChange={(e) => set('capacity', e.target.value)}
              className={inputClass(fieldErrors.capacity)}
            />
            {fieldErrors.capacity && <p className="mt-1 text-xs text-red-600">{fieldErrors.capacity}</p>}
          </div>
        </div>

        <div>
          <label htmlFor="ev-location" className="block text-sm font-medium text-stone-700 mb-1.5">Location</label>
          <input
            id="ev-location"
            type="text"
            value={form.location}
            onChange={(e) => set('location', e.target.value)}
            placeholder="The Loft, 42 Main Street"
            className={inputClass(fieldErrors.location)}
          />
          {fieldErrors.location && <p className="mt-1 text-xs text-red-600">{fieldErrors.location}</p>}
        </div>

        {formError && (
          <p className="rounded-lg bg-red-50 border border-red-100 px-3.5 py-2.5 text-sm text-red-700">{formError}</p>
        )}

        <div className="flex justify-end gap-3 pt-2">
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg px-4 py-2.5 text-sm font-medium text-stone-600 hover:bg-stone-100 transition-colors"
          >
            Cancel
          </button>
          <button
            type="submit"
            disabled={saving}
            className="rounded-lg bg-emerald-600 px-5 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-emerald-700 disabled:opacity-60 disabled:cursor-not-allowed transition-colors"
          >
            {saving ? 'Saving…' : editing ? 'Save changes' : 'Create event'}
          </button>
        </div>
      </form>
    </Modal>
  );
}
