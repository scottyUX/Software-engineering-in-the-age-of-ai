import { CalendarDays, MapPin, Users, ArrowRight } from 'lucide-react';
import type { Event } from '@/types';
import { isUpcoming, isEventFull } from '@/lib/format';

interface Props {
  event: Event;
  attending: number;
  onOpen: () => void;
}

export default function EventCard({ event, attending, onOpen }: Props) {
  const upcoming = isUpcoming(event);
  const date = new Date(event.starts_at);
  const full = isEventFull(event, attending);
  const spotsLeft = event.capacity > 0 ? Math.max(event.capacity - attending, 0) : null;

  return (
    <button
      onClick={onOpen}
      className="group text-left w-full bg-white rounded-2xl shadow-sm ring-1 ring-slate-200 p-6 hover:shadow-md hover:ring-slate-300 transition-all duration-200 focus:outline-none focus:ring-2 focus:ring-slate-900"
    >
      <div className="flex items-start gap-5">
        <div
          className={`shrink-0 w-16 rounded-xl px-2 py-3 text-center ${
            upcoming ? 'bg-slate-900 text-white' : 'bg-slate-100 text-slate-600'
          }`}
        >
          <div className="text-[11px] font-medium uppercase tracking-wide opacity-80">
            {date.toLocaleString(undefined, { month: 'short' })}
          </div>
          <div className="text-2xl font-bold leading-tight">{date.getDate()}</div>
        </div>

        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-2 flex-wrap">
            <span
              className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs font-medium ${
                upcoming ? 'bg-emerald-100 text-emerald-800' : 'bg-slate-100 text-slate-600'
              }`}
            >
              <CalendarDays size={11} />
              {upcoming ? 'Upcoming' : 'Past'}
            </span>
            {full && upcoming && (
              <span className="rounded-full bg-amber-100 text-amber-800 px-2 py-0.5 text-xs font-medium">
                Event full
              </span>
            )}
          </div>
          <h3 className="mt-1.5 text-lg font-semibold text-slate-900 group-hover:text-slate-700 transition-colors leading-snug">
            {event.title}
          </h3>
          <p className="mt-1 text-sm text-slate-500 flex items-center gap-1.5">
            <MapPin size={14} className="shrink-0" />
            <span className="truncate">{event.location}</span>
          </p>
          <div className="mt-3 flex items-center gap-4 text-sm text-slate-600">
            <span className="inline-flex items-center gap-1.5">
              <Users size={14} className="text-slate-400" />
              {event.capacity > 0 ? `${attending} / ${event.capacity} going` : `${attending} going`}
            </span>
            {spotsLeft !== null && upcoming && !full && (
              <span className="text-slate-400">· {spotsLeft} {spotsLeft === 1 ? 'spot' : 'spots'} left</span>
            )}
          </div>
        </div>

        <div className="hidden sm:flex items-center text-slate-300 group-hover:text-slate-900 transition-colors">
          <ArrowRight size={20} />
        </div>
      </div>
    </button>
  );
}
