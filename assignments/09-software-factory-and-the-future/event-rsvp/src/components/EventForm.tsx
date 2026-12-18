import { useState } from 'react';
import type { EventInput } from '@/lib/types';

interface EventFormProps {
  initial?: EventInput;
  submitLabel: string;
  onSubmit: (input: EventInput) => Promise<string | null>;
  onCancel: () => void;
}

export default function EventForm({
  initial,
  submitLabel,
  onSubmit,
  onCancel,
}: EventFormProps) {
  const [title, setTitle] = useState(initial?.title ?? '');
  const [description, setDescription] = useState(initial?.description ?? '');
  const [startsAt, setStartsAt] = useState(initial?.starts_at ?? '');
  const [location, setLocation] = useState(initial?.location ?? '');
  const [capacity, setCapacity] = useState(
    initial ? String(initial.capacity) : ''
  );
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  function validate(): boolean {
    const next: Record<string, string> = {};
    if (!title.trim()) next.title = 'Please give your event a title.';
    if (!startsAt) next.starts_at = 'Please pick a date and time.';
    if (!location.trim()) next.location = 'Please add a location.';
    const cap = Number(capacity);
    if (!capacity.trim()) {
      next.capacity = 'Please set a capacity (0 for unlimited).';
    } else if (!Number.isInteger(cap) || cap < 0) {
      next.capacity = 'Capacity must be a whole number of 0 or more.';
    }
    setErrors(next);
    return Object.keys(next).length === 0;
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setFormError(null);
    if (!validate()) return;
    setSaving(true);
    const error = await onSubmit({
      title: title.trim(),
      description: description.trim(),
      starts_at: new Date(startsAt).toISOString(),
      location: location.trim(),
      capacity: Number(capacity),
    });
    setSaving(false);
    if (error) setFormError(error);
  }

  const inputClass =
    'w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 placeholder-slate-400 focus:border-amber-500 focus:outline-none focus:ring-2 focus:ring-amber-500/30';

  return (
    <form onSubmit={handleSubmit} className="space-y-5">
      {formError && (
        <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {formError}
        </div>
      )}

      <div>
        <label htmlFor="title" className="mb-1 block text-sm font-medium text-slate-700">
          Title <span className="text-red-500">*</span>
        </label>
        <input
          id="title"
          className={inputClass}
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          placeholder="Summer garden party"
        />
        {errors.title && <p className="mt-1 text-xs text-red-600">{errors.title}</p>}
      </div>

      <div>
        <label
          htmlFor="description"
          className="mb-1 block text-sm font-medium text-slate-700"
        >
          Description
        </label>
        <textarea
          id="description"
          rows={4}
          className={inputClass}
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          placeholder="What should attendees know about this event?"
        />
      </div>

      <div className="grid gap-5 sm:grid-cols-2">
        <div>
          <label
            htmlFor="starts_at"
            className="mb-1 block text-sm font-medium text-slate-700"
          >
            Date &amp; time <span className="text-red-500">*</span>
          </label>
          <input
            id="starts_at"
            type="datetime-local"
            className={inputClass}
            value={startsAt}
            onChange={(e) => setStartsAt(e.target.value)}
          />
          {errors.starts_at && (
            <p className="mt-1 text-xs text-red-600">{errors.starts_at}</p>
          )}
        </div>

        <div>
          <label
            htmlFor="capacity"
            className="mb-1 block text-sm font-medium text-slate-700"
          >
            Capacity <span className="text-red-500">*</span>
          </label>
          <input
            id="capacity"
            type="number"
            min={0}
            step={1}
            className={inputClass}
            value={capacity}
            onChange={(e) => setCapacity(e.target.value)}
            placeholder="e.g. 50 (0 = unlimited)"
          />
          {errors.capacity && (
            <p className="mt-1 text-xs text-red-600">{errors.capacity}</p>
          )}
        </div>
      </div>

      <div>
        <label
          htmlFor="location"
          className="mb-1 block text-sm font-medium text-slate-700"
        >
          Location <span className="text-red-500">*</span>
        </label>
        <input
          id="location"
          className={inputClass}
          value={location}
          onChange={(e) => setLocation(e.target.value)}
          placeholder="Community hall, 12 Main St"
        />
        {errors.location && (
          <p className="mt-1 text-xs text-red-600">{errors.location}</p>
        )}
      </div>

      <div className="flex gap-3 pt-2">
        <button
          type="submit"
          disabled={saving}
          className="rounded-lg bg-amber-600 px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-amber-700 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {saving ? 'Saving…' : submitLabel}
        </button>
        <button
          type="button"
          onClick={onCancel}
          className="rounded-lg border border-slate-300 px-5 py-2.5 text-sm font-semibold text-slate-700 transition hover:bg-slate-100"
        >
          Cancel
        </button>
      </div>
    </form>
  );
}
