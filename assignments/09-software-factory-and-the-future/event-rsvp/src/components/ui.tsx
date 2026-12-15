import { AlertCircle, CalendarX2, Loader2, Users } from 'lucide-react';
import type { Rsvp } from '@/types';

export function Spinner({ label = 'Loading…' }: { label?: string }) {
  return (
    <div className="flex items-center justify-center gap-3 py-16 text-neutral-500">
      <Loader2 className="w-5 h-5 animate-spin" />
      <span>{label}</span>
    </div>
  );
}

export function ErrorNote({ message }: { message: string }) {
  return (
    <div
      role="alert"
      className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700"
    >
      {message}
    </div>
  );
}

export function FieldError({ message }: { message: string }) {
  return (
    <p className="mt-1 text-sm text-red-600 flex items-center gap-1">
      <AlertCircle className="w-3.5 h-3.5" />
      {message}
    </p>
  );
}

export function EmptyState({
  title,
  hint,
}: {
  title: string;
  hint?: string;
}) {
  return (
    <div className="rounded-xl border border-dashed border-neutral-300 bg-white p-12 text-center">
      <CalendarX2 className="w-10 h-10 mx-auto text-neutral-400" />
      <h3 className="mt-4 font-medium text-neutral-900">{title}</h3>
      {hint && <p className="mt-1 text-sm text-neutral-500">{hint}</p>}
    </div>
  );
}

export function CountBadge({
  yes,
  capacity,
}: {
  yes: number;
  capacity: number;
}) {
  const full = yes >= capacity;
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium ${
        full
          ? 'bg-red-50 text-red-700 border border-red-200'
          : 'bg-teal-50 text-teal-700 border border-teal-200'
      }`}
    >
      <Users className="w-3.5 h-3.5" />
      {full ? 'Event full — ' : ''}
      {yes} / {capacity} going
    </span>
  );
}

export function RsvpList({ rsvps }: { rsvps: Rsvp[] }) {
  if (rsvps.length === 0) {
    return <p className="text-sm text-neutral-500 py-4">No RSVPs yet.</p>;
  }
  return (
    <ul className="divide-y divide-neutral-100">
      {rsvps.map((r) => (
        <li
          key={r.id}
          className="py-3 flex items-center justify-between gap-3"
        >
          <div className="min-w-0">
            <p className="text-sm font-medium text-neutral-900 truncate">
              {r.attendee_name}
            </p>
            <p className="text-xs text-neutral-500 truncate">{r.email}</p>
          </div>
          <span
            className={`shrink-0 rounded-full px-2.5 py-0.5 text-xs font-medium ${
              r.status === 'yes'
                ? 'bg-teal-50 text-teal-700 border border-teal-200'
                : 'bg-neutral-100 text-neutral-600 border border-neutral-200'
            }`}
          >
            {r.status === 'yes' ? 'Going' : 'Not going'}
          </span>
        </li>
      ))}
    </ul>
  );
}
