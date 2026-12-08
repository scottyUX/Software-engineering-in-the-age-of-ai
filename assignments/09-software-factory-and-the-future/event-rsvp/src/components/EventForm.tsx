import { useState } from 'react';
import { CalendarDays, MapPin, Users, FileText, Tag, X } from 'lucide-react';
import type { EventInput } from '@/types';
import { toDatetimeLocal } from '@/lib/format';

interface Props {
  initial?: {
    title: string;
    description: string;
    starts_at: string;
    location: string;
    capacity: number;
  };
  onSubmit: (input: EventInput) => Promise<void>;
  onCancel?: () => void;
  submitLabel: string;
}

interface FieldErrors {
  title?: string;
  description?: string;
  starts_at?: string;
  location?: string;
  capacity?: string;
}

export default function EventForm({ initial, onSubmit, onCancel, submitLabel }: Props) {
  const [title, setTitle] = useState(initial?.title ?? '');
  const [description, setDescription] = useState(initial?.description ?? '');
  const [startsAt, setStartsAt] = useState(initial ? toDatetimeLocal(initial.starts_at) : '');
  const [location, setLocation] = useState(initial?.location ?? '');
  const [capacity, setCapacity] = useState(initial ? String(initial.capacity) : '');
  const [errors, setErrors] = useState<FieldErrors>({});
  const [serverError, setServerError] = useState('');
  const [saving, setSaving] = useState(false);

  function validate(): boolean {
    const next: FieldErrors = {};
    if (!title.trim()) next.title = 'Please give your event a title.';
    if (!description.trim()) next.description = 'A short description helps guests know what to expect.';
    if (!startsAt) next.starts_at = 'Please pick a date and time.';
    else if (new Date(startsAt).toString() === 'Invalid Date') next.starts_at = 'That date does not look right.';
    if (!location.trim()) next.location = 'Where is it happening?';
    const cap = Number(capacity);
    if (!capacity.trim()) next.capacity = 'How many people can attend?';
    else if (!Number.isInteger(cap) || cap < 1) next.capacity = 'Capacity must be a whole number of at least 1.';
    setErrors(next);
    return Object.keys(next).length === 0;
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setServerError('');
    if (!validate()) return;
    setSaving(true);
    try {
      await onSubmit({
        title: title.trim(),
        description: description.trim(),
        starts_at: new Date(startsAt).toISOString(),
        location: location.trim(),
        capacity: Number(capacity),
      });
    } catch (err) {
      setServerError(err instanceof Error ? err.message : 'Something went wrong. Please try again.');
      setSaving(false);
    }
  }

  const inputCls = (hasError: boolean) =>
    `w-full rounded-lg border bg-white px-3 py-2.5 pl-10 text-sm text-slate-900 placeholder:text-slate-400 outline-none transition focus:ring-2 ${
      hasError
        ? 'border-rose-300 focus:border-rose-400 focus:ring-rose-100'
        : 'border-slate-300 focus:border-teal-500 focus:ring-teal-100'
    }`;

  return (
    <form onSubmit={handleSubmit} noValidate className="space-y-5">
      <div>
        <label htmlFor="title" className="mb-1.5 block text-sm font-medium text-slate-700">Event title</label>
        <div className="relative">
          <Tag className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <input id="title" value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Summer launch party" className={inputCls(!!errors.title)} />
        </div>
        {errors.title && <p className="mt-1.5 text-xs text-rose-600">{errors.title}</p>}
      </div>

      <div>
        <label htmlFor="description" className="mb-1.5 block text-sm font-medium text-slate-700">Description</label>
        <div className="relative">
          <FileText className="pointer-events-none absolute left-3 top-3 h-4 w-4 text-slate-400" />
          <textarea id="description" value={description} onChange={(e) => setDescription(e.target.value)} rows={4} placeholder="What is this event about?" className={`${inputCls(!!errors.description)} resize-none`} />
        </div>
        {errors.description && <p className="mt-1.5 text-xs text-rose-600">{errors.description}</p>}
      </div>

      <div className="grid gap-5 sm:grid-cols-2">
        <div>
          <label htmlFor="starts_at" className="mb-1.5 block text-sm font-medium text-slate-700">Date &amp; time</label>
          <div className="relative">
            <CalendarDays className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input id="starts_at" type="datetime-local" value={startsAt} onChange={(e) => setStartsAt(e.target.value)} className={`${inputCls(!!errors.starts_at)} pr-3`} />
          </div>
          {errors.starts_at && <p className="mt-1.5 text-xs text-rose-600">{errors.starts_at}</p>}
        </div>
        <div>
          <label htmlFor="capacity" className="mb-1.5 block text-sm font-medium text-slate-700">Capacity</label>
          <div className="relative">
            <Users className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input id="capacity" type="number" min={1} value={capacity} onChange={(e) => setCapacity(e.target.value)} placeholder="50" className={inputCls(!!errors.capacity)} />
          </div>
          {errors.capacity && <p className="mt-1.5 text-xs text-rose-600">{errors.capacity}</p>}
        </div>
      </div>

      <div>
        <label htmlFor="location" className="mb-1.5 block text-sm font-medium text-slate-700">Location</label>
        <div className="relative">
          <MapPin className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <input id="location" value={location} onChange={(e) => setLocation(e.target.value)} placeholder="123 Main St, Springfield" className={inputCls(!!errors.location)} />
        </div>
        {errors.location && <p className="mt-1.5 text-xs text-rose-600">{errors.location}</p>}
      </div>

      {serverError && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">{serverError}</div>
      )}

      <div className="flex items-center gap-3">
        <button
          type="submit"
          disabled={saving}
          className="inline-flex items-center rounded-lg bg-teal-600 px-5 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-teal-700 focus:outline-none focus:ring-2 focus:ring-teal-500 focus:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {saving ? 'Saving…' : submitLabel}
        </button>
        {onCancel && (
          <button
            type="button"
            onClick={onCancel}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 px-4 py-2.5 text-sm font-medium text-slate-600 transition hover:bg-slate-50"
          >
            <X className="h-4 w-4" />
            Cancel
          </button>
        )}
      </div>
    </form>
  );
}