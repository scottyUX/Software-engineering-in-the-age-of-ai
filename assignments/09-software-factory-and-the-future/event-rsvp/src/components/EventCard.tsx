import { Link } from 'react-router-dom';
import { CalendarDays, MapPin, Users } from 'lucide-react';
import type { EventWithCounts } from '@/types';
import { formatDateTime } from '@/lib/format';

export default function EventCard({ event }: { event: EventWithCounts }) {
  const isFull = event.yes_count >= event.capacity;
  const pct = Math.min(100, Math.round((event.yes_count / event.capacity) * 100));

  return (
    <Link
      to={`/events/${event.id}`}
      className="group block rounded-xl border border-slate-200 bg-white p-5 shadow-sm transition hover:-translate-y-0.5 hover:border-teal-300 hover:shadow-md"
    >
      <div className="flex items-start justify-between gap-3">
        <h3 className="text-base font-semibold text-slate-900 group-hover:text-teal-700">{event.title}</h3>
        <span
          className={`shrink-0 rounded-full px-2.5 py-0.5 text-xs font-medium ${
            isFull ? 'bg-rose-100 text-rose-700' : 'bg-emerald-100 text-emerald-700'
          }`}
        >
          {isFull ? 'Event full' : 'Open'}
        </span>
      </div>
      <p className="mt-1 line-clamp-2 text-sm text-slate-500">{event.description}</p>
      <dl className="mt-3 space-y-1.5 text-sm text-slate-600">
        <div className="flex items-center gap-2">
          <CalendarDays className="h-4 w-4 text-slate-400" />
          <dd>{formatDateTime(event.starts_at)}</dd>
        </div>
        <div className="flex items-center gap-2">
          <MapPin className="h-4 w-4 text-slate-400" />
          <dd className="truncate">{event.location}</dd>
        </div>
      </dl>
      <div className="mt-4">
        <div className="flex items-center justify-between text-xs font-medium text-slate-500">
          <span className="inline-flex items-center gap-1">
            <Users className="h-3.5 w-3.5" />
            {event.yes_count} going
          </span>
          <span>
            {event.yes_count} / {event.capacity}
          </span>
        </div>
        <div className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-slate-100">
          <div
            className={`h-full rounded-full transition-all ${isFull ? 'bg-rose-400' : 'bg-teal-500'}`}
            style={{ width: `${pct}%` }}
          />
        </div>
      </div>
    </Link>
  );
}