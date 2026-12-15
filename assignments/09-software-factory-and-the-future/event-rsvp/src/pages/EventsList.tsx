import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { CalendarDays, MapPin, ArrowRight } from 'lucide-react';
import { supabase } from '@/lib/supabase';
import type { EventWithCounts } from '@/types';
import { Spinner, ErrorNote, EmptyState, CountBadge } from '@/components/ui';

function formatDate(iso: string) {
  return new Date(iso).toLocaleString(undefined, {
    weekday: 'short',
    month: 'short',
    day: 'numeric',
    hour: 'numeric',
    minute: '2-digit',
  });
}

export default function EventsList() {
  const [events, setEvents] = useState<EventWithCounts[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;

    async function load() {
      const { data, error: err } = await supabase
        .from('events')
        .select('*, rsvps(status)')
        .order('starts_at', { ascending: true });

      if (cancelled) return;
      if (err) {
        setError('Could not load events. Please try refreshing the page.');
        setLoading(false);
        return;
      }

      const withCounts: EventWithCounts[] = (data ?? []).map((row) => {
        const { id, title, description, starts_at, location, capacity, created_at, rsvps } =
          row as EventRow;
        const yes = rsvps.filter((r) => r.status === 'yes').length;
        const no = rsvps.filter((r) => r.status === 'no').length;
        return { id, title, description, starts_at, location, capacity, created_at, yes_count: yes, no_count: no };
      });

      setEvents(withCounts);
      setLoading(false);
    }

    load();
    return () => {
      cancelled = true;
    };
  }, []);

  if (loading) return <Spinner label="Loading events…" />;
  if (error) return <ErrorNote message={error} />;

  if (events.length === 0) {
    return (
      <EmptyState
        title="No events yet"
        hint="Create your first event to start collecting RSVPs."
      />
    );
  }

  return (
    <div>
      <h1 className="text-2xl font-semibold tracking-tight mb-6">Upcoming events</h1>
      <ul className="space-y-4">
        {events.map((event) => (
          <li key={event.id}>
            <Link
              to={`/events/${event.id}`}
              className="block rounded-xl border border-neutral-200 bg-white p-5 hover:border-teal-300 hover:shadow-sm transition-all"
            >
              <div className="flex items-start justify-between gap-4">
                <div className="min-w-0">
                  <h2 className="font-semibold text-lg text-neutral-900">
                    {event.title}
                  </h2>
                  {event.description && (
                    <p className="mt-1 text-sm text-neutral-600 line-clamp-2">
                      {event.description}
                    </p>
                  )}
                  <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1 text-sm text-neutral-500">
                    <span className="inline-flex items-center gap-1.5">
                      <CalendarDays className="w-4 h-4" />
                      {formatDate(event.starts_at)}
                    </span>
                    <span className="inline-flex items-center gap-1.5">
                      <MapPin className="w-4 h-4" />
                      {event.location}
                    </span>
                  </div>
                </div>
                <div className="shrink-0 flex flex-col items-end gap-3">
                  <CountBadge yes={event.yes_count} capacity={event.capacity} />
                  <span className="inline-flex items-center gap-1 text-sm font-medium text-teal-700">
                    View
                    <ArrowRight className="w-4 h-4" />
                  </span>
                </div>
              </div>
            </Link>
          </li>
        ))}
      </ul>
    </div>
  );
}

type EventRow = Omit<EventWithCounts, 'yes_count' | 'no_count'> & {
  rsvps: { status: string }[];
};
