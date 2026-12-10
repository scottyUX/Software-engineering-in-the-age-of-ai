import { useState } from 'react';
import type { Event } from '@/types';

interface Props {
  event?: Event;
  onSave: (values: {
    title: string;
    description: string;
    location: string;
    starts_at: string;
    capacity: number;
  }) => Promise<string | null>;
  onCancel: () => void;
}

function toLocalInputValue(iso: string): string {
  const d = new Date(iso);
  const pad = (n: number) => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

const inputClasses =
  'w-full rounded-lg border border-slate-300 px-3.5 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-slate-900 focus:border-slate-900 transition';

export default function EventForm({ event, onSave, onCancel }: Props) {
  const [title, setTitle] = useState(event?.title ?? '');
  const [description, setDescription] = useState(event?.description ?? '');
  const [location, setLocation] = useState(event?.location ?? '');
  const [startsAt, setStartsAt] = useState(
    event ? toLocalInputValue(event.starts_at) : '',
  );
  const [capacity, setCapacity] = useState(event ? String(event.capacity) : '50');
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [saving, setSaving] = useState(false);

  function validate(): boolean {
    const next: Record<string, string> = {};
    if (!title.trim()) next.title = 'Please give the event a title.';
    if (!location.trim()) next.location = 'Please add a location.';
    if (!startsAt) {
      next.startsAt = 'Please pick a date and time.';
    } else if (new Date(startsAt).toString() === 'Invalid Date') {
      next.startsAt = 'That date does not look right.';
    } else if (!event && new Date(startsAt).getTime() < Date.now()) {
      next.startsAt = 'The event must be in the future.';
    }
    const cap = Number(capacity);
    if (!Number.isInteger(cap) || cap < 0) {
      next.capacity = 'Capacity must be a whole number of 0 or more (0 = unlimited).';
    }
    setErrors(next);
    return Object.keys(next).length === 0;
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!validate()) return;
    setSaving(true);
    const err = await onSave({
      title: title.trim(),
      description: description.trim(),
      location: location.trim(),
      starts_at: new Date(startsAt).toISOString(),
      capacity: Number(capacity),
    });
    setSaving(false);
    if (err) setErrors({ form: err });
  }

  return (
    <div className="bg-white rounded-2xl shadow-sm ring-1 ring-slate-200 p-6 sm:p-8">
      <h2 className="text-xl font-bold text-slate-900 tracking-tight">
        {event ? 'Edit event' : 'Create an event'}
      </h2>
      {errors.form && (
        <div className="mt-4 rounded-lg bg-rose-50 border border-rose-200 px-3 py-2.5 text-sm text-rose-800">
          {errors.form}
        </div>
      )}
      <form onSubmit={handleSubmit} className="mt-6 space-y-4" noValidate>
        <div>
          <label htmlFor="title" className="block text-sm font-medium text-slate-700 mb-1.5">
            Title
          </label>
          <input
            id="title"
            type="text"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Summer product launch"
            className={inputClasses}
          />
          {errors.title && <p className="mt-1 text-xs text-rose-600">{errors.title}</p>}
        </div>
        <div>
          <label htmlFor="description" className="block text-sm font-medium text-slate-700 mb-1.5">
            Description <span className="font-normal text-slate-400">(optional)</span>
          </label>
          <textarea
            id="description"
            rows={3}
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="What should guests know about this event?"
            className={inputClasses}
          />
        </div>
        <div>
          <label htmlFor="location" className="block text-sm font-medium text-slate-700 mb-1.5">
            Location
          </label>
          <input
            id="location"
            type="text"
            value={location}
            onChange={(e) => setLocation(e.target.value)}
            placeholder="The Loft, 248 Market Street, San Francisco"
            className={inputClasses}
          />
          {errors.location && <p className="mt-1 text-xs text-rose-600">{errors.location}</p>}
        </div>
        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label htmlFor="startsAt" className="block text-sm font-medium text-slate-700 mb-1.5">
              Date &amp; time
            </label>
            <input
              id="startsAt"
              type="datetime-local"
              value={startsAt}
              onChange={(e) => setStartsAt(e.target.value)}
              className={inputClasses}
            />
            {errors.startsAt && <p className="mt-1 text-xs text-rose-600">{errors.startsAt}</p>}
          </div>
          <div>
            <label htmlFor="capacity" className="block text-sm font-medium text-slate-700 mb-1.5">
              Capacity
            </label>
            <input
              id="capacity"
              type="number"
              min={0}
              value={capacity}
              onChange={(e) => setCapacity(e.target.value)}
              className={inputClasses}
            />
            <p className="mt-1 text-xs text-slate-500">Set 0 for unlimited.</p>
            {errors.capacity && <p className="mt-1 text-xs text-rose-600">{errors.capacity}</p>}
          </div>
        </div>
        <div className="flex gap-3 pt-2">
          <button
            type="submit"
            disabled={saving}
            className="rounded-lg bg-slate-900 px-5 py-2.5 text-sm font-semibold text-white hover:bg-slate-800 focus:outline-none focus:ring-2 focus:ring-slate-900 focus:ring-offset-2 transition-colors disabled:opacity-60 disabled:cursor-not-allowed"
          >
            {saving ? 'Saving…' : event ? 'Save changes' : 'Create event'}
          </button>
          <button
            type="button"
            onClick={onCancel}
            className="rounded-lg border border-slate-300 bg-white px-5 py-2.5 text-sm font-medium text-slate-700 hover:bg-slate-50 transition-colors"
          >
            Cancel
          </button>
        </div>
      </form>
    </div>
  );
}
