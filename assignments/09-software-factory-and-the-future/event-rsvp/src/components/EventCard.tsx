import { useState } from 'react';
import { CalendarDays, MapPin, Users } from 'lucide-react';
import type { Event } from '@/lib/types';
import { formatDateTime, yesCount } from '@/lib/utils';

interface EventCardProps {
  event: Event;
  onOpen: (id: string) => void;
  onDelete: (id: string) => void;
}

export default function EventCard({ event, onOpen, onDelete }: EventCardProps) {
  const yes = yesCount(event);
  const full = event.capacity > 0 && yes >= event.capacity;
  const [showConfirm, setShowConfirm] = useState(false);

  const barPct =
    event.capacity > 0 ? Math.min(100, (yes / event.capacity) * 100) : 0;

  return (
    <div className="flex flex-col rounded-2xl border border-slate-200 bg-white p-6 shadow-sm transition hover:shadow-md">
      <div className="flex items-start justify-between gap-3">
        <h3 className="text-lg font-semibold text-slate-900">
          <button
            type="button"
            onClick={() => onOpen(event.id)}
            className="text-left hover:text-amber-700"
          >
            {event.title}
          </button>
        </h3>
        {full && (
          <span className="shrink-0 rounded-full bg-red-100 px-3 py-1 text-xs font-semibold text-red-700">
            Event full
          </span>
        )}
      </div>

      {event.description && (
        <p className="mt-2 line-clamp-2 text-sm text-slate-600">
          {event.description}
        </p>
      )}

      <div className="mt-4 space-y-1.5 text-sm text-slate-700">
        <p className="flex items-center gap-2">
          <CalendarDays className="h-4 w-4 text-amber-600" />
          {formatDateTime(event.starts_at)}
        </p>
        <p className="flex items-center gap-2">
          <MapPin className="h-4 w-4 text-amber-600" />
          {event.location}
        </p>
      </div>

      <div className="mt-4">
        <div className="flex items-center justify-between text-xs text-slate-500">
          <span className="flex items-center gap-1.5">
            <Users className="h-3.5 w-3.5" />
            {yes} {event.capacity > 0 ? `of ${event.capacity}` : 'going'}
          </span>
        </div>
        {event.capacity > 0 && (
          <div className="mt-1.5 h-1.5 w-full overflow-hidden rounded-full bg-slate-100">
            <div
              className={`h-full rounded-full transition-all ${
                full ? 'bg-red-500' : 'bg-emerald-500'
              }`}
              style={{ width: `${barPct}%` }}
            />
          </div>
        )}
      </div>

      <div className="mt-5 flex items-center gap-2">
        <button
          type="button"
          onClick={() => onOpen(event.id)}
          className="rounded-lg bg-amber-600 px-4 py-2 text-sm font-semibold text-white transition hover:bg-amber-700"
        >
          View &amp; RSVP
        </button>
        {showConfirm ? (
          <span className="flex items-center gap-2 text-xs text-slate-600">
            Delete this event?
            <button
              type="button"
              onClick={() => {
                setShowConfirm(false);
                onDelete(event.id);
              }}
              className="font-semibold text-red-600 hover:underline"
            >
              Yes
            </button>
            <button
              type="button"
              onClick={() => setShowConfirm(false)}
              className="font-semibold text-slate-500 hover:underline"
            >
              No
            </button>
          </span>
        ) : (
          <button
            type="button"
            onClick={() => setShowConfirm(true)}
            className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 transition hover:bg-slate-100"
          >
            Delete
          </button>
        )}
      </div>
    </div>
  );
}
