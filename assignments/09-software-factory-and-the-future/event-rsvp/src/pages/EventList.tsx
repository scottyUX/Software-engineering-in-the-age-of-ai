import { useEffect, useState } from 'react';
import { CalendarPlus, Users, ChevronRight, Search, RefreshCw } from 'lucide-react';
import EventMeta from '@/components/EventMeta';
import EventFormModal from '@/components/EventFormModal';
import { fetchEvents, friendlyError, type EventWithCounts } from '@/lib/events';

type Filter = 'all' | 'available';

export default function EventList({ onOpenEvent }: { onOpenEvent: (id: string) => void }) {
  const [events, setEvents] = useState<EventWithCounts[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [filter, setFilter] = useState<Filter>('all');
  const [query, setQuery] = useState('');
  const [createOpen, setCreateOpen] = useState(false);

  const load = async () => {
    setLoading(true);
    setLoadError(null);
    try {
      setEvents(await fetchEvents());
    } catch (err) {
      setLoadError(friendlyError(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const now = Date.now();
  const visible = events
    .filter((e) => (filter === 'available' ? e.yes_count < e.capacity : true))
    .filter((e) => {
      const q = query.trim().toLowerCase();
      if (!q) return true;
      return (
        e.title.toLowerCase().includes(q) ||
        e.location.toLowerCase().includes(q) ||
        e.description.toLowerCase().includes(q)
      );
    })
    .sort((a, b) => {
      const aPast = new Date(a.starts_at).getTime() < now;
      const bPast = new Date(b.starts_at).getTime() < now;
      if (aPast !== bPast) return aPast ? 1 : -1;
      return aPast
        ? new Date(b.starts_at).getTime() - new Date(a.starts_at).getTime()
        : new Date(a.starts_at).getTime() - new Date(b.starts_at).getTime();
    });

  const upcoming = visible.filter((e) => new Date(e.starts_at).getTime() >= now);
  const past = visible.filter((e) => new Date(e.starts_at).getTime() < now);

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-stone-900">Events</h1>
          <p className="text-sm text-stone-500 mt-0.5">
            {events.length} {events.length === 1 ? 'event' : 'events'} scheduled
          </p>
        </div>
        <button
          onClick={() => setCreateOpen(true)}
          className="inline-flex items-center justify-center gap-2 rounded-lg bg-emerald-600 px-4 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-emerald-700 active:scale-[0.98] transition-all"
        >
          <CalendarPlus className="h-4 w-4" />
          Create event
        </button>
      </div>

      <div className="flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-stone-400" />
          <input
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search events…"
            className="w-full rounded-lg border border-stone-300 bg-white py-2.5 pl-9 pr-3 text-sm text-stone-900 placeholder:text-stone-400 outline-none transition-colors focus:ring-2 focus:ring-emerald-500/30 focus:border-emerald-500"
          />
        </div>
        <div className="flex rounded-lg border border-stone-300 bg-white p-1 self-start">
          {(['all', 'available'] as Filter[]).map((f) => (
            <button
              key={f}
              onClick={() => setFilter(f)}
              className={`rounded-md px-3.5 py-1.5 text-sm font-medium capitalize transition-colors ${
                filter === f ? 'bg-stone-900 text-white' : 'text-stone-600 hover:text-stone-900'
              }`}
            >
              {f}
            </button>
          ))}
        </div>
      </div>

      {loading && (
        <div className="grid gap-4 sm:grid-cols-2">
          {Array.from({ length: 4 }).map((_, i) => (
            <div key={i} className="rounded-xl border border-stone-200 bg-white p-5 animate-pulse">
              <div className="h-5 w-2/3 rounded bg-stone-200" />
              <div className="mt-3 h-4 w-1/2 rounded bg-stone-100" />
              <div className="mt-4 h-2 w-full rounded bg-stone-100" />
            </div>
          ))}
        </div>
      )}

      {loadError && (
        <div className="flex items-center justify-between rounded-xl border border-red-100 bg-red-50 px-4 py-3 text-sm text-red-700">
          <span>{loadError}</span>
          <button onClick={load} className="inline-flex items-center gap-1.5 font-medium underline underline-offset-2 hover:text-red-900">
            <RefreshCw className="h-3.5 w-3.5" /> Retry
          </button>
        </div>
      )}

      {!loading && !loadError && visible.length === 0 && (
        <div className="rounded-xl border border-dashed border-stone-300 bg-white/60 px-6 py-14 text-center">
          <Users className="mx-auto h-10 w-10 text-stone-300" />
          <p className="mt-3 font-medium text-stone-700">
            {events.length === 0 ? 'No events yet' : 'No events match your search'}
          </p>
          <p className="mt-1 text-sm text-stone-500">
            {events.length === 0 ? 'Create your first event to start collecting RSVPs.' : 'Try a different search or filter.'}
          </p>
        </div>
      )}

      {!loading && !loadError && upcoming.length > 0 && (
        <div className="grid gap-4 sm:grid-cols-2">
          {upcoming.map((event) => (
            <EventCard key={event.id} event={event} onOpenEvent={onOpenEvent} />
          ))}
        </div>
      )}

      {!loading && !loadError && past.length > 0 && (
        <div>
          <h2 className="text-xs font-semibold uppercase tracking-wider text-stone-400 mb-3">Past events</h2>
          <div className="grid gap-4 sm:grid-cols-2 opacity-75">
            {past.map((event) => (
              <EventCard key={event.id} event={event} onOpenEvent={onOpenEvent} />
            ))}
          </div>
        </div>
      )}

      <EventFormModal open={createOpen} onClose={() => setCreateOpen(false)} onSaved={load} />
    </div>
  );
}

function EventCard({ event, onOpenEvent }: { event: EventWithCounts; onOpenEvent: (id: string) => void }) {
  return (
    <button
      onClick={() => onOpenEvent(event.id)}
      className="group text-left rounded-xl border border-stone-200 bg-white p-5 shadow-sm hover:shadow-md hover:border-stone-300 hover:-translate-y-0.5 transition-all duration-200"
    >
      <div className="flex items-start justify-between gap-3">
        <h3 className="font-semibold text-stone-900 group-hover:text-emerald-700 transition-colors">{event.title}</h3>
        <ChevronRight className="mt-0.5 h-4 w-4 shrink-0 text-stone-300 group-hover:text-emerald-600 group-hover:translate-x-0.5 transition-all" />
      </div>
      {event.description && <p className="mt-1.5 text-sm text-stone-500 line-clamp-2">{event.description}</p>}
      <div className="mt-4">
        <EventMeta
          startsAt={event.starts_at}
          location={event.location}
          yesCount={event.yes_count}
          capacity={event.capacity}
        />
      </div>
    </button>
  );
}
