import { CalendarDays, MapPin, Users } from 'lucide-react';
import { formatDateTime } from '@/lib/api';
import type { EventWithCounts } from '@/lib/api';

export function CapacityBadge({ event }: { event: EventWithCounts }) {
  const isFull = event.isFull;
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-semibold ${
        isFull
          ? 'bg-red-50 text-red-700 ring-1 ring-inset ring-red-200'
          : 'bg-teal-50 text-teal-800 ring-1 ring-inset ring-teal-200'
      }`}
    >
      <Users className="h-3.5 w-3.5" aria-hidden />
      {isFull ? 'Event full · ' : ''}
      {event.yesCount} / {event.capacity} going
    </span>
  );
}

export default function EventCard({ event }: { event: EventWithCounts }) {
  return (
    <a
      href={`/events/${event.id}`}
      className="card group block p-5 transition hover:-translate-y-0.5 hover:shadow-md focus:outline-none focus-visible:ring-2 focus-visible:ring-teal-700"
    >
      <div className="flex items-start justify-between gap-3">
        <h3 className="font-display text-lg font-semibold text-stone-900 group-hover:text-teal-800">
          {event.title}
        </h3>
        <CapacityBadge event={event} />
      </div>
      <p className="mt-2 line-clamp-2 text-sm leading-relaxed text-stone-600">
        {event.description || 'No description provided.'}
      </p>
      <div className="mt-4 flex flex-wrap items-center gap-x-4 gap-y-1 text-sm text-stone-500">
        <span className="inline-flex items-center gap-1.5">
          <CalendarDays className="h-4 w-4 text-stone-400" aria-hidden />
          {formatDateTime(event.dateTime)}
        </span>
        <span className="inline-flex items-center gap-1.5">
          <MapPin className="h-4 w-4 text-stone-400" aria-hidden />
          {event.location}
        </span>
      </div>
    </a>
  );
}
