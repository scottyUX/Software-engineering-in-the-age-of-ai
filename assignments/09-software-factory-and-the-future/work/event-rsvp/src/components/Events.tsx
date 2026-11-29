import { useState } from 'react';
import { CalendarDays, MapPin, Users, Pencil, Trash2, ArrowLeft, Ticket } from 'lucide-react';
import { formatDate, type EventInput, type EventWithCounts, type Rsvp } from '@/lib/types';
import { toLocalInputValue, validateEventFields } from '@/lib/validation';

interface EventFormProps {
  initial?: EventWithCounts | null;
  onSubmit: (input: EventInput) => Promise<void>;
  onCancel?: () => void;
  submitLabel: string;
}

export function EventForm({ initial, onSubmit, onCancel, submitLabel }: EventFormProps) {
  const [title, setTitle] = useState(initial?.title ?? '');
  const [description, setDescription] = useState(initial?.description ?? '');
  const [startsAt, setStartsAt] = useState(
    initial ? toLocalInputValue(initial.starts_at) : ''
  );
  const [location, setLocation] = useState(initial?.location ?? '');
  const [capacity, setCapacity] = useState(initial ? String(initial.capacity) : '');
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [formError, setFormError] = useState('');
  const [saving, setSaving] = useState(false);

  const validate = (): EventInput | null => {
    const next = validateEventFields({
      title,
      startsAt,
      location,
      capacity,
      existing: initial ? { yesCount: initial.yes_count, startsAt: initial.starts_at } : null,
    });
    const cap = Number(capacity);
    setErrors(next);
    if (Object.keys(next).length > 0) return null;
    return {
      title: title.trim(),
      description: description.trim(),
      starts_at: new Date(startsAt).toISOString(),
      location: location.trim(),
      capacity: cap,
    };
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError('');
    const input = validate();
    if (!input) return;
    setSaving(true);
    try {
      await onSubmit(input);
    } catch (err) {
      setFormError(err instanceof Error ? err.message : 'Something went wrong. Please try again.');
    } finally {
      setSaving(false);
    }
  };

  const inputClass = (hasError: boolean) =>
    `w-full rounded-lg border bg-white px-3 py-2 text-sm text-slate-900 placeholder:text-slate-400 focus:outline-none focus:ring-2 transition-colors ${
      hasError
        ? 'border-rose-400 focus:border-rose-500 focus:ring-rose-200'
        : 'border-slate-300 focus:border-teal-500 focus:ring-teal-200'
    }`;

  return (
    <form onSubmit={handleSubmit} className="space-y-5" noValidate>
      <div>
        <label htmlFor="title" className="mb-1.5 block text-sm font-medium text-slate-700">
          Title <span className="text-rose-500">*</span>
        </label>
        <input
          id="title"
          type="text"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          placeholder="Summer rooftop social"
          className={inputClass(!!errors.title)}
        />
        {errors.title && <p className="mt-1 text-xs text-rose-600">{errors.title}</p>}
      </div>

      <div>
        <label htmlFor="description" className="mb-1.5 block text-sm font-medium text-slate-700">
          Description
        </label>
        <textarea
          id="description"
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          rows={3}
          placeholder="What should attendees expect?"
          className={inputClass(false)}
        />
      </div>

      <div className="grid gap-5 sm:grid-cols-2">
        <div>
          <label htmlFor="starts_at" className="mb-1.5 block text-sm font-medium text-slate-700">
            Date &amp; time <span className="text-rose-500">*</span>
          </label>
          <input
            id="starts_at"
            type="datetime-local"
            value={startsAt}
            onChange={(e) => setStartsAt(e.target.value)}
            className={inputClass(!!errors.starts_at)}
          />
          {errors.starts_at && <p className="mt-1 text-xs text-rose-600">{errors.starts_at}</p>}
        </div>

        <div>
          <label htmlFor="capacity" className="mb-1.5 block text-sm font-medium text-slate-700">
            Capacity <span className="text-rose-500">*</span>
          </label>
          <input
            id="capacity"
            type="number"
            min={1}
            value={capacity}
            onChange={(e) => setCapacity(e.target.value)}
            placeholder="50"
            className={inputClass(!!errors.capacity)}
          />
          {errors.capacity && <p className="mt-1 text-xs text-rose-600">{errors.capacity}</p>}
        </div>
      </div>

      <div>
        <label htmlFor="location" className="mb-1.5 block text-sm font-medium text-slate-700">
          Location <span className="text-rose-500">*</span>
        </label>
        <input
          id="location"
          type="text"
          value={location}
          onChange={(e) => setLocation(e.target.value)}
          placeholder="123 Main St, Springfield"
          className={inputClass(!!errors.location)}
        />
        {errors.location && <p className="mt-1 text-xs text-rose-600">{errors.location}</p>}
      </div>

      {formError && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700" role="alert">
          {formError}
        </div>
      )}

      <div className="flex gap-3">
        <button
          type="submit"
          disabled={saving}
          className="inline-flex items-center gap-2 rounded-lg bg-teal-600 px-5 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-teal-700 focus:outline-none focus:ring-2 focus:ring-teal-400 focus:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {saving ? 'Saving…' : submitLabel}
        </button>
        {onCancel && (
          <button
            type="button"
            onClick={onCancel}
            className="rounded-lg border border-slate-300 bg-white px-5 py-2.5 text-sm font-semibold text-slate-700 transition hover:bg-slate-50"
          >
            Cancel
          </button>
        )}
      </div>
    </form>
  );
}

function CapacityBadge({ event }: { event: EventWithCounts }) {
  const spotsLeft = Math.max(event.capacity - event.yes_count, 0);
  const isFull = event.yes_count >= event.capacity;
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-semibold ${
        isFull ? 'bg-rose-100 text-rose-700' : 'bg-teal-100 text-teal-800'
      }`}
    >
      <Ticket className="h-3.5 w-3.5" aria-hidden />
      {isFull
        ? 'Event full'
        : `${event.yes_count} / ${event.capacity} going · ${spotsLeft} spot${spotsLeft === 1 ? '' : 's'} left`}
    </span>
  );
}

interface EventCardProps {
  event: EventWithCounts;
  onOpen: () => void;
  onEdit: () => void;
  onDelete: () => void;
}

export function EventCard({ event, onOpen, onEdit, onDelete }: EventCardProps) {
  return (
    <div className="group relative rounded-2xl border border-slate-200 bg-white p-6 shadow-sm transition hover:border-teal-300 hover:shadow-md">
      <div className="flex items-start justify-between gap-4">
        <div className="min-w-0">
          <button
            onClick={onOpen}
            className="text-left text-lg font-semibold text-slate-900 transition-colors hover:text-teal-700"
          >
            {event.title}
          </button>
          <div className="mt-2 flex flex-col gap-1 text-sm text-slate-500">
            <span className="inline-flex items-center gap-1.5">
              <CalendarDays className="h-4 w-4 text-slate-400" aria-hidden />
              {formatDate(event.starts_at)}
            </span>
            <span className="inline-flex items-center gap-1.5">
              <MapPin className="h-4 w-4 text-slate-400" aria-hidden />
              {event.location}
            </span>
          </div>
        </div>
        <div className="flex shrink-0 gap-1 opacity-0 transition-opacity group-hover:opacity-100 focus-within:opacity-100">
          <button
            onClick={onEdit}
            aria-label={`Edit ${event.title}`}
            className="rounded-lg p-2 text-slate-400 transition hover:bg-slate-100 hover:text-slate-700"
          >
            <Pencil className="h-4 w-4" />
          </button>
          <button
            onClick={onDelete}
            aria-label={`Delete ${event.title}`}
            className="rounded-lg p-2 text-slate-400 transition hover:bg-rose-50 hover:text-rose-600"
          >
            <Trash2 className="h-4 w-4" />
          </button>
        </div>
      </div>
      <div className="mt-4 flex items-center justify-between gap-3">
        <CapacityBadge event={event} />
        <button
          onClick={onOpen}
          className="inline-flex items-center gap-1.5 text-sm font-medium text-teal-700 transition hover:text-teal-800"
        >
          View &amp; RSVP
          <ArrowLeft className="h-4 w-4 rotate-180" aria-hidden />
        </button>
      </div>
    </div>
  );
}

function Stat({ label, value, tone }: { label: string; value: string; tone: string }) {
  return (
    <div className={`rounded-xl px-4 py-3 ${tone}`}>
      <p className="text-2xl font-bold leading-tight">{value}</p>
      <p className="text-xs font-medium uppercase tracking-wide opacity-75">{label}</p>
    </div>
  );
}

interface RsvpListProps {
  rsvps: Rsvp[];
}

export function RsvpList({ rsvps }: RsvpListProps) {
  if (rsvps.length === 0) {
    return <p className="text-sm text-slate-500">No RSVPs yet — be the first!</p>;
  }
  return (
    <ul className="divide-y divide-slate-100">
      {rsvps.map((r) => (
        <li key={r.id} className="flex items-center justify-between gap-3 py-2.5">
          <div className="min-w-0">
            <p className="truncate text-sm font-medium text-slate-900">{r.attendee_name}</p>
          </div>
          <span
            className={`shrink-0 rounded-full px-2.5 py-0.5 text-xs font-semibold ${
              r.status === 'yes' ? 'bg-teal-100 text-teal-800' : 'bg-slate-100 text-slate-600'
            }`}
          >
            {r.status === 'yes' ? 'Going' : 'Not going'}
          </span>
        </li>
      ))}
    </ul>
  );
}

interface EventDetailProps {
  event: EventWithCounts;
  rsvps: Rsvp[];
  onBack: () => void;
  onEdit: () => void;
  onDelete: () => void;
  children: React.ReactNode;
}

export function EventDetail({ event, rsvps, onBack, onEdit, onDelete, children }: EventDetailProps) {
  const isFull = event.yes_count >= event.capacity;
  const pct = Math.min((event.yes_count / event.capacity) * 100, 100);

  return (
    <div className="space-y-6">
      <button
        onClick={onBack}
        className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-500 transition hover:text-slate-800"
      >
        <ArrowLeft className="h-4 w-4" aria-hidden />
        All events
      </button>

      <div className="rounded-2xl border border-slate-200 bg-white p-8 shadow-sm">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <h1 className="text-3xl font-bold tracking-tight text-slate-900">{event.title}</h1>
            <div className="mt-3 flex flex-col gap-1.5 text-sm text-slate-600">
              <span className="inline-flex items-center gap-2">
                <CalendarDays className="h-4 w-4 text-slate-400" aria-hidden />
                {formatDate(event.starts_at)}
              </span>
              <span className="inline-flex items-center gap-2">
                <MapPin className="h-4 w-4 text-slate-400" aria-hidden />
                {event.location}
              </span>
            </div>
          </div>
          <div className="flex gap-1">
            <button
              onClick={onEdit}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 px-3 py-2 text-sm font-medium text-slate-700 transition hover:bg-slate-50"
            >
              <Pencil className="h-4 w-4" aria-hidden />
              Edit
            </button>
            <button
              onClick={onDelete}
              className="inline-flex items-center gap-1.5 rounded-lg border border-rose-200 px-3 py-2 text-sm font-medium text-rose-600 transition hover:bg-rose-50"
            >
              <Trash2 className="h-4 w-4" aria-hidden />
              Delete
            </button>
          </div>
        </div>

        {event.description && (
          <p className="mt-5 whitespace-pre-line text-slate-700">{event.description}</p>
        )}

        <div className="mt-6">
          <div className="mb-2 flex items-center justify-between text-sm font-medium">
            <span className="inline-flex items-center gap-1.5 text-slate-700">
              <Users className="h-4 w-4 text-slate-400" aria-hidden />
              {event.yes_count} of {event.capacity} going
            </span>
            <span className={isFull ? 'text-rose-600' : 'text-teal-700'}>
              {isFull ? 'Event full' : `${event.capacity - event.yes_count} spots left`}
            </span>
          </div>
          <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-100">
            <div
              className={`h-full rounded-full transition-all duration-500 ${
                isFull ? 'bg-rose-500' : 'bg-teal-500'
              }`}
              style={{ width: `${pct}%` }}
            />
          </div>
        </div>
      </div>

      {children}

      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="mb-4 grid grid-cols-2 gap-3 sm:grid-cols-3">
          <Stat label="Going" value={String(event.yes_count)} tone="bg-teal-50 text-teal-900" />
          <Stat label="Not going" value={String(event.no_count)} tone="bg-slate-50 text-slate-900" />
          <Stat label="Capacity" value={String(event.capacity)} tone="bg-sky-50 text-sky-900" />
        </div>
        <h2 className="mb-2 text-sm font-semibold uppercase tracking-wide text-slate-500">
          Attendee list
        </h2>
        <RsvpList rsvps={rsvps} />
      </div>
    </div>
  );
}
