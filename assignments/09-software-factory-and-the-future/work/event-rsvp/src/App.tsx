import { useCallback, useEffect, useState } from 'react';
import { CalendarPlus, CalendarRange, RefreshCw } from 'lucide-react';
import { supabase } from '@/lib/supabase';
import {
  createEvent,
  deleteEvent,
  fetchEvents,
  fetchRsvps,
  updateEvent,
} from '@/lib/api';
import type { EventInput, EventWithCounts, Rsvp } from '@/lib/types';
import { EventCard, EventDetail, EventForm } from '@/components/Events';
import { RsvpForm } from '@/components/RsvpForm';

type View =
  | { name: 'list' }
  | { name: 'create' }
  | { name: 'detail'; eventId: string }
  | { name: 'edit'; eventId: string };

export default function App() {
  const [view, setView] = useState<View>({ name: 'list' });
  const [events, setEvents] = useState<EventWithCounts[]>([]);
  const [rsvps, setRsvps] = useState<Rsvp[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState('');
  const [deletingId, setDeletingId] = useState<string | null>(null);

  const loadEvents = useCallback(async () => {
    setLoadError('');
    try {
      const data = await fetchEvents();
      setEvents(data);
    } catch (err) {
      setLoadError(err instanceof Error ? err.message : 'Could not load events.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadEvents();
  }, [loadEvents]);

  // Keep counts in sync when RSVPs change elsewhere (e.g. a second browser tab).
  useEffect(() => {
    const channel = supabase
      .channel('rsvps-live')
      .on(
        'postgres_changes',
        { event: '*', schema: 'public', table: 'rsvps' },
        () => {
          loadEvents();
          setView((v) => {
            if (v.name === 'detail' || v.name === 'edit') {
              fetchRsvps(v.eventId).then(setRsvps).catch(() => undefined);
            }
            return v;
          });
        }
      )
      .subscribe();

    return () => {
      supabase.removeChannel(channel);
    };
  }, [loadEvents]);

  const loadRsvps = useCallback(async (eventId: string) => {
    try {
      const data = await fetchRsvps(eventId);
      setRsvps(data);
    } catch {
      setRsvps([]);
    }
  }, []);

  const currentEvent =
    view.name === 'detail' || view.name === 'edit'
      ? events.find((e) => e.id === view.eventId)
      : undefined;

  useEffect(() => {
    if (view.name === 'detail') loadRsvps(view.eventId);
  }, [view, loadRsvps]);

  const handleCreate = async (input: EventInput) => {
    const created = await createEvent(input);
    await loadEvents();
    setView({ name: 'detail', eventId: created.id });
  };

  const handleUpdate = async (eventId: string, input: EventInput) => {
    await updateEvent(eventId, input);
    await loadEvents();
    setView({ name: 'detail', eventId });
  };

  const handleDelete = async (eventId: string) => {
    if (deletingId) return; // ignore double clicks while a delete is in flight
    setDeletingId(eventId);
    try {
      await deleteEvent(eventId);
      setEvents((prev) => prev.filter((e) => e.id !== eventId));
      setView({ name: 'list' });
    } catch (err) {
      setLoadError(err instanceof Error ? err.message : 'Could not delete the event.');
    } finally {
      setDeletingId(null);
    }
  };

  const confirmDelete = (eventId: string, title: string) => {
    if (window.confirm(`Delete "${title}"? All of its RSVPs will be removed too.`)) {
      handleDelete(eventId);
    }
  };

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <header className="border-b border-slate-200 bg-white/80 backdrop-blur">
        <div className="mx-auto flex max-w-4xl items-center justify-between gap-4 px-6 py-4">
          <button
            onClick={() => setView({ name: 'list' })}
            className="inline-flex items-center gap-2 text-lg font-bold tracking-tight text-slate-900 transition hover:text-teal-700"
          >
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-teal-600 text-white">
              <CalendarRange className="h-5 w-5" aria-hidden />
            </span>
            Event RSVP
          </button>
          {view.name === 'list' && (
            <button
              onClick={() => setView({ name: 'create' })}
              className="inline-flex items-center gap-2 rounded-lg bg-teal-600 px-4 py-2 text-sm font-semibold text-white shadow-sm transition hover:bg-teal-700 focus:outline-none focus:ring-2 focus:ring-teal-400 focus:ring-offset-2"
            >
              <CalendarPlus className="h-4 w-4" aria-hidden />
              Create event
            </button>
          )}
        </div>
      </header>

      <main className="mx-auto max-w-4xl px-6 py-10">
        {loadError && (
          <div role="alert" className="mb-6 rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
            {loadError}
          </div>
        )}

        {view.name === 'list' && (
          <section>
            <div className="mb-6 flex items-end justify-between gap-4">
              <div>
                <h1 className="text-2xl font-bold tracking-tight">Upcoming events</h1>
                <p className="mt-1 text-sm text-slate-500">
                  Pick an event to see details and RSVP.
                </p>
              </div>
              <button
                onClick={() => {
                  setLoading(true);
                  loadEvents();
                }}
                aria-label="Refresh events"
                className="rounded-lg p-2 text-slate-400 transition hover:bg-slate-100 hover:text-slate-700"
              >
                <RefreshCw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} aria-hidden />
              </button>
            </div>

            {loading ? (
              <div className="space-y-4">
                {[0, 1, 2].map((i) => (
                  <div key={i} className="h-36 animate-pulse rounded-2xl bg-slate-100" />
                ))}
              </div>
            ) : events.length === 0 ? (
              <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-12 text-center">
                <CalendarRange className="mx-auto h-10 w-10 text-slate-300" aria-hidden />
                <p className="mt-3 font-medium text-slate-700">No events yet</p>
                <p className="mt-1 text-sm text-slate-500">
                  Create your first event to start collecting RSVPs.
                </p>
                <button
                  onClick={() => setView({ name: 'create' })}
                  className="mt-5 inline-flex items-center gap-2 rounded-lg bg-teal-600 px-4 py-2 text-sm font-semibold text-white transition hover:bg-teal-700"
                >
                  <CalendarPlus className="h-4 w-4" aria-hidden />
                  Create event
                </button>
              </div>
            ) : (
              <div className="grid gap-4 sm:grid-cols-2">
                {events.map((event) => (
                  <EventCard
                    key={event.id}
                    event={event}
                    onOpen={() => setView({ name: 'detail', eventId: event.id })}
                    onEdit={() => setView({ name: 'edit', eventId: event.id })}
                    onDelete={() => confirmDelete(event.id, event.title)}
                  />
                ))}
              </div>
            )}
          </section>
        )}

        {view.name === 'create' && (
          <section className="mx-auto max-w-xl">
            <h1 className="text-2xl font-bold tracking-tight">Create an event</h1>
            <p className="mb-6 mt-1 text-sm text-slate-500">
              Fill in the details below. Attendees can RSVP right after you publish.
            </p>
            <div className="rounded-2xl border border-slate-200 bg-white p-8 shadow-sm">
              <EventForm
                submitLabel="Create event"
                onSubmit={handleCreate}
                onCancel={() => setView({ name: 'list' })}
              />
            </div>
          </section>
        )}

        {view.name === 'edit' &&
          (currentEvent ? (
            <section className="mx-auto max-w-xl">
              <h1 className="text-2xl font-bold tracking-tight">Edit event</h1>
              <p className="mb-6 mt-1 text-sm text-slate-500">
                Update the details below — existing RSVPs are kept.
              </p>
              <div className="rounded-2xl border border-slate-200 bg-white p-8 shadow-sm">
                <EventForm
                  initial={currentEvent}
                  submitLabel="Save changes"
                  onSubmit={(input) => handleUpdate(currentEvent.id, input)}
                  onCancel={() => setView({ name: 'detail', eventId: currentEvent.id })}
                />
              </div>
            </section>
          ) : (
            <p className="text-sm text-slate-500">Loading event…</p>
          ))}

        {view.name === 'detail' &&
          (currentEvent ? (
            <EventDetail
              event={currentEvent}
              rsvps={rsvps}
              onBack={() => setView({ name: 'list' })}
              onEdit={() => setView({ name: 'edit', eventId: currentEvent.id })}
              onDelete={() => confirmDelete(currentEvent.id, currentEvent.title)}
            >
              <RsvpForm event={currentEvent} onRsvpChanged={() => loadRsvps(currentEvent.id)} />
            </EventDetail>
          ) : (
            <p className="text-sm text-slate-500">Loading event…</p>
          ))}
      </main>

      <footer className="border-t border-slate-200 py-6 text-center text-xs text-slate-400">
        Event RSVP — built with React and Supabase
      </footer>
    </div>
  );
}
