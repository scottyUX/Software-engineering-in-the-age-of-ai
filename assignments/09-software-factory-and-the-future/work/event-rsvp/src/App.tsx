import { useEffect, useMemo, useState } from 'react';
import { CalendarDays, RefreshCw, Search, Plus } from 'lucide-react';
import type { Event, Rsvp, RsvpStatus } from '@/types';
import { supabase } from '@/lib/supabase';
import { isUpcoming, countRsvps } from '@/lib/format';
import EventCard from '@/components/EventCard';
import EventDetail from '@/components/EventDetail';
import EventForm from '@/components/EventForm';

type Filter = 'upcoming' | 'past' | 'all';
type View =
  | { name: 'list' }
  | { name: 'detail'; id: string }
  | { name: 'create' }
  | { name: 'edit'; id: string };

export default function App() {
  const [events, setEvents] = useState<Event[]>([]);
  const [rsvps, setRsvps] = useState<Rsvp[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [view, setView] = useState<View>({ name: 'list' });
  const [filter, setFilter] = useState<Filter>('upcoming');
  const [query, setQuery] = useState('');

  async function load() {
    setLoading(true);
    setLoadError(null);
    const [eventsRes, rsvpsRes] = await Promise.all([
      supabase.from('events').select('*').order('starts_at', { ascending: true }),
      supabase.from('rsvps').select('id, event_id, name, status, created_at').order('created_at', { ascending: false }),
    ]);
    if (eventsRes.error || rsvpsRes.error) {
      setLoadError('Something went wrong loading events. Please try again.');
      setLoading(false);
      return;
    }
    setEvents(eventsRes.data ?? []);
    setRsvps(rsvpsRes.data ?? []);
    setLoading(false);
  }

  useEffect(() => {
    load();
  }, []);

  const rsvpsByEvent = useMemo(() => {
    const map = new Map<string, Rsvp[]>();
    for (const r of rsvps) {
      const list = map.get(r.event_id) ?? [];
      list.push(r);
      map.set(r.event_id, list);
    }
    return map;
  }, [rsvps]);

  const visibleEvents = useMemo(() => {
    const now = Date.now();
    let list = events;
    if (filter === 'upcoming') {
      list = list.filter((e) => new Date(e.starts_at).getTime() > now);
    } else if (filter === 'past') {
      list = list.filter((e) => new Date(e.starts_at).getTime() <= now);
      list = [...list].reverse();
    }
    const q = query.trim().toLowerCase();
    if (q) {
      list = list.filter(
        (e) =>
          e.title.toLowerCase().includes(q) ||
          e.location.toLowerCase().includes(q) ||
          (e.description ?? '').toLowerCase().includes(q),
      );
    }
    return list;
  }, [events, filter, query]);

  const selected = 'id' in view ? events.find((e) => e.id === view.id) ?? null : null;

  async function saveEvent(values: {
    title: string;
    description: string;
    location: string;
    starts_at: string;
    capacity: number;
  }): Promise<string | null> {
    const isEdit = view.name === 'edit';
    const result = isEdit && selected
      ? await supabase.from('events').update(values).eq('id', selected.id).select().maybeSingle()
      : await supabase.from('events').insert(values).select().maybeSingle();

    if (result.error) {
      return isEdit
        ? 'The changes could not be saved. Please try again.'
        : 'The event could not be created. Please try again.';
    }
    if (result.data) {
      const saved = result.data as Event;
      setEvents((prev) =>
        isEdit ? prev.map((e) => (e.id === saved.id ? saved : e)) : [...prev, saved],
      );
      setView({ name: 'detail', id: saved.id });
    }
    return null;
  }

  async function deleteEvent(id: string) {
    const { error } = await supabase.from('events').delete().eq('id', id);
    if (error) {
      setLoadError('The event could not be deleted. Please try again.');
      return;
    }
    setEvents((prev) => prev.filter((e) => e.id !== id));
    setRsvps((prev) => prev.filter((r) => r.event_id !== id));
    setView({ name: 'list' });
  }

  async function submitRsvp(eventId: string, input: { name: string; email: string; status: RsvpStatus }) {
    if (!input.name || !input.email) return 'Please fill in your name and email.';
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(input.email)) {
      return 'Please enter a valid email address.';
    }
    const tokenKey = `rsvp_token_${eventId}_${input.email.toLowerCase()}`;
    const { data, error } = await supabase.rpc('rsvp_submit', {
      p_event_id: eventId,
      p_name: input.name,
      p_email: input.email,
      p_status: input.status,
      p_token: window.localStorage.getItem(tokenKey),
    });
    if (error) {
      const msg = typeof error.message === 'string' ? error.message : '';
      if (msg.includes('already replied')) {
        return 'This email has already replied to this event.';
      }
      if (msg.includes('Event full') || msg.includes('capacity')) {
        return 'Event full — sorry, this event has reached its capacity and cannot accept more "yes" replies.';
      }
      if (msg.startsWith('Please ')) return msg;
      return 'Your RSVP could not be saved. Please check your details and try again.';
    }
    if (typeof data === 'string') {
      window.localStorage.setItem(tokenKey, data);
    }
    const { data: fresh, error: reloadError } = await supabase
      .from('rsvps')
      .select('id, event_id, name, status, created_at')
      .eq('event_id', eventId)
      .order('created_at', { ascending: false });
    if (!reloadError && fresh) {
      setRsvps((prev) => [...prev.filter((r) => r.event_id !== eventId), ...(fresh as Rsvp[])]);
    }
    return null;
  }

  if (view.name === 'create') {
    return (
      <div className="min-h-screen bg-slate-50">
        <div className="mx-auto max-w-2xl px-4 py-10 sm:py-14">
          <button
            onClick={() => setView({ name: 'list' })}
            className="text-sm font-medium text-slate-600 hover:text-slate-900 transition-colors"
          >
            ← Back to events
          </button>
          <div className="mt-6">
            <EventForm onSave={saveEvent} onCancel={() => setView({ name: 'list' })} />
          </div>
        </div>
      </div>
    );
  }

  if (view.name === 'edit' && selected) {
    return (
      <div className="min-h-screen bg-slate-50">
        <div className="mx-auto max-w-2xl px-4 py-10 sm:py-14">
          <button
            onClick={() => setView({ name: 'detail', id: selected.id })}
            className="text-sm font-medium text-slate-600 hover:text-slate-900 transition-colors"
          >
            ← Back to event
          </button>
          <div className="mt-6">
            <EventForm
              event={selected}
              onSave={saveEvent}
              onCancel={() => setView({ name: 'detail', id: selected.id })}
            />
          </div>
        </div>
      </div>
    );
  }

  if (view.name === 'detail' && selected) {
    const selectedRsvps = rsvpsByEvent.get(selected.id) ?? [];
    return (
      <div className="min-h-screen bg-slate-50">
        <div className="mx-auto max-w-5xl px-4 py-10 sm:py-14">
          <EventDetail
            event={selected}
            rsvps={selectedRsvps}
            onSubmit={(rsvp) => submitRsvp(selected.id, rsvp)}
            onEdit={() => setView({ name: 'edit', id: selected.id })}
            onDelete={() => deleteEvent(selected.id)}
            onBack={() => setView({ name: 'list' })}
          />
        </div>
      </div>
    );
  }

  const upcomingCount = events.filter(isUpcoming).length;

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="bg-white border-b border-slate-200">
        <div className="mx-auto max-w-5xl px-4 py-6 sm:py-8">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-slate-900 text-white">
              <CalendarDays size={20} />
            </div>
            <div>
              <h1 className="text-xl font-bold text-slate-900 tracking-tight">Events</h1>
              <p className="text-sm text-slate-500">
                {upcomingCount} upcoming {upcomingCount === 1 ? 'event' : 'events'} · RSVP in seconds
              </p>
            </div>
            <div className="ml-auto flex gap-2">
              <button
                onClick={load}
                className="inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 transition-colors"
                disabled={loading}
              >
                <RefreshCw size={14} className={loading ? 'animate-spin' : ''} />
                Refresh
              </button>
              <button
                onClick={() => setView({ name: 'create' })}
                className="inline-flex items-center gap-2 rounded-lg bg-slate-900 px-3.5 py-2 text-sm font-semibold text-white hover:bg-slate-800 transition-colors"
              >
                <Plus size={14} />
                New event
              </button>
            </div>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-5xl px-4 py-8 sm:py-10">
        <div className="flex flex-col sm:flex-row gap-4 sm:items-center">
          <div className="flex rounded-lg border border-slate-300 bg-white p-1">
            {(['upcoming', 'past', 'all'] as Filter[]).map((f) => (
              <button
                key={f}
                onClick={() => setFilter(f)}
                className={`rounded-md px-4 py-1.5 text-sm font-medium capitalize transition-colors ${
                  filter === f ? 'bg-slate-900 text-white' : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                {f}
              </button>
            ))}
          </div>
          <div className="relative sm:ml-auto sm:w-72">
            <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
            <input
              type="search"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search events…"
              className="w-full rounded-lg border border-slate-300 bg-white py-2 pl-9 pr-3 text-sm text-slate-900 placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-slate-900 focus:border-slate-900 transition"
            />
          </div>
        </div>

        {loadError && (
          <div className="mt-6 rounded-xl bg-rose-50 border border-rose-200 px-4 py-3 text-sm text-rose-800">
            {loadError}
          </div>
        )}

        {loading ? (
          <div className="mt-6 space-y-4">
            {[0, 1, 2].map((i) => (
              <div key={i} className="h-32 rounded-2xl bg-white ring-1 ring-slate-200 animate-pulse" />
            ))}
          </div>
        ) : visibleEvents.length === 0 ? (
          <div className="mt-6 rounded-2xl bg-white ring-1 ring-slate-200 p-12 text-center">
            <CalendarDays size={32} className="mx-auto text-slate-300" />
            <p className="mt-3 text-sm font-medium text-slate-900">No events found</p>
            <p className="mt-1 text-sm text-slate-500">
              {query ? 'Try a different search term.' : 'Create your first event to get started.'}
            </p>
            {!query && (
              <button
                onClick={() => setView({ name: 'create' })}
                className="mt-5 inline-flex items-center gap-2 rounded-lg bg-slate-900 px-4 py-2 text-sm font-semibold text-white hover:bg-slate-800 transition-colors"
              >
                <Plus size={14} /> New event
              </button>
            )}
          </div>
        ) : (
          <div className="mt-6 space-y-4">
            {visibleEvents.map((event) => {
              const counts = countRsvps(rsvpsByEvent.get(event.id) ?? []);
              return (
                <EventCard
                  key={event.id}
                  event={event}
                  attending={counts.attending}
                  onOpen={() => setView({ name: 'detail', id: event.id })}
                />
              );
            })}
          </div>
        )}
      </main>

      <footer className="border-t border-slate-200 py-6">
        <p className="text-center text-xs text-slate-400">Event RSVP · Built with Bolt</p>
      </footer>
    </div>
  );
}
