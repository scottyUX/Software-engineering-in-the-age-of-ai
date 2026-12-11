import { useEffect, useState } from 'react';
import { CalendarPlus, Search } from 'lucide-react';
import { api } from '@/lib/api';
import type { EventWithCounts } from '@/lib/api';
import EventCard from '@/components/EventCard';

export default function EventsListPage() {
  const [events, setEvents] = useState<EventWithCounts[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [query, setQuery] = useState('');

  useEffect(() => {
    api
      .listEvents()
      .then((res) => setEvents(res.events))
      .catch(() => setError('Could not load events. Please refresh the page.'))
      .finally(() => setLoading(false));
  }, []);

  const filtered = events.filter(
    (e) =>
      e.title.toLowerCase().includes(query.toLowerCase()) ||
      e.location.toLowerCase().includes(query.toLowerCase())
  );

  return (
    <div>
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-3xl font-bold tracking-tight text-stone-900">Events</h1>
          <p className="mt-1 text-stone-600">Browse upcoming events and RSVP to save your spot.</p>
        </div>
        <a href="/events/new" className="btn-primary">
          <CalendarPlus className="h-4 w-4" aria-hidden />
          Create event
        </a>
      </div>

      <div className="relative mt-6 max-w-md">
        <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-stone-400" aria-hidden />
        <input
          type="search"
          className="input pl-9"
          placeholder="Search by title or location…"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          aria-label="Search events"
        />
      </div>

      {loading ? (
        <div className="mt-8 grid gap-4 sm:grid-cols-2">
          {[0, 1, 2, 3].map((i) => (
            <div key={i} className="card h-40 animate-pulse bg-stone-100" />
          ))}
        </div>
      ) : error ? (
        <div className="mt-8 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      ) : filtered.length === 0 ? (
        <div className="card mt-8 p-10 text-center">
          <p className="font-display text-lg font-semibold text-stone-900">
            {events.length === 0 ? 'No events yet' : 'No events match your search'}
          </p>
          <p className="mt-1 text-sm text-stone-600">
            {events.length === 0
              ? 'Create your first event to start collecting RSVPs.'
              : 'Try a different title or location.'}
          </p>
        </div>
      ) : (
        <div className="mt-8 grid gap-4 sm:grid-cols-2">
          {filtered.map((event) => (
            <EventCard key={event.id} event={event} />
          ))}
        </div>
      )}
    </div>
  );
}
