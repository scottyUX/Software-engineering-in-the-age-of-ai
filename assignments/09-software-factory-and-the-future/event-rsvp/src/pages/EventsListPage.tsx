import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { CalendarPlus, PartyPopper } from 'lucide-react';
import EventCard from '@/components/EventCard';
import { fetchEvents } from '@/lib/data';
import type { EventWithCounts } from '@/types';

export default function EventsListPage() {
  const [events, setEvents] = useState<EventWithCounts[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    fetchEvents()
      .then(setEvents)
      .catch((err) => setError(err?.message ?? 'Could not load events.'))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {[0, 1, 2].map((i) => (
          <div key={i} className="h-52 animate-pulse rounded-xl bg-white shadow-sm" />
        ))}
      </div>
    );
  }

  if (error) {
    return (
      <div className="rounded-xl border border-rose-200 bg-rose-50 px-5 py-4 text-sm text-rose-700">{error}</div>
    );
  }

  if (events.length === 0) {
    return (
      <div className="flex flex-col items-center rounded-xl border border-dashed border-slate-300 bg-white px-6 py-16 text-center">
        <PartyPopper className="h-10 w-10 text-teal-500" />
        <h2 className="mt-4 text-lg font-semibold text-slate-900">No events yet</h2>
        <p className="mt-1 max-w-sm text-sm text-slate-500">Create your first event and start collecting RSVPs from your guests.</p>
        <Link
          to="/events/new"
          className="mt-6 inline-flex items-center gap-2 rounded-lg bg-teal-600 px-5 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-teal-700"
        >
          <CalendarPlus className="h-4 w-4" />
          Create event
        </Link>
      </div>
    );
  }

  return (
    <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
      {events.map((event) => (
        <EventCard key={event.id} event={event} />
      ))}
    </div>
  );
}