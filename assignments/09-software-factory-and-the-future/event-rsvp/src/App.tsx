import { useCallback, useEffect, useState } from 'react';
import { CalendarPlus, PartyPopper } from 'lucide-react';
import EventCard from '@/components/EventCard';
import EventDetail from '@/components/EventDetail';
import EventForm from '@/components/EventForm';
import type { Event, EventInput } from '@/lib/types';
import { createEvent, deleteEvent, getEvents, updateEvent } from '@/lib/api';

type View =
  | { name: 'list' }
  | { name: 'detail'; eventId: string }
  | { name: 'create' }
  | { name: 'edit'; event: Event };

export default function App() {
  const [view, setView] = useState<View>({ name: 'list' });
  const [events, setEvents] = useState<Event[]>([]);
  const [loading, setLoading] = useState(true);
  const [listError, setListError] = useState<string | null>(null);
  const [refreshKey, setRefreshKey] = useState(0);

  const loadEvents = useCallback(async () => {
    setLoading(true);
    setListError(null);
    const { data, error } = await getEvents();
    if (error) setListError(error);
    else setEvents(data ?? []);
    setLoading(false);
  }, []);

  useEffect(() => {
    void loadEvents();
  }, [loadEvents, refreshKey]);

  const refresh = () => setRefreshKey((k) => k + 1);

  async function handleCreate(input: EventInput): Promise<string | null> {
    const { error } = await createEvent(input);
    if (error) return error;
    refresh();
    setView({ name: 'list' });
    return null;
  }

  async function handleUpdate(input: EventInput): Promise<string | null> {
    if (view.name !== 'edit') return null;
    const { error } = await updateEvent(view.event.id, input);
    if (error) return error;
    refresh();
    setView({ name: 'detail', eventId: view.event.id });
    return null;
  }

  async function handleDelete(id: string) {
    const { error } = await deleteEvent(id);
    if (error) {
      setListError(error);
      return;
    }
    refresh();
  }

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-5xl items-center justify-between px-4 py-4 sm:px-6">
          <button
            type="button"
            onClick={() => setView({ name: 'list' })}
            className="flex items-center gap-2"
          >
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-amber-600 text-white">
              <PartyPopper className="h-5 w-5" />
            </span>
            <span className="text-lg font-bold tracking-tight text-slate-900">
              RSVPly
            </span>
          </button>
          <button
            type="button"
            onClick={() => setView({ name: 'create' })}
            className="flex items-center gap-2 rounded-lg bg-amber-600 px-4 py-2 text-sm font-semibold text-white transition hover:bg-amber-700"
          >
            <CalendarPlus className="h-4 w-4" />
            Create event
          </button>
        </div>
      </header>

      <main className="mx-auto max-w-5xl px-4 py-8 sm:px-6 sm:py-10">
        {view.name === 'list' && (
          <>
            <div className="mb-8">
              <h1 className="text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
                Upcoming events
              </h1>
              <p className="mt-1 text-sm text-slate-500">
                Browse events and let organizers know if you can make it.
              </p>
            </div>

            {loading ? (
              <div className="py-24 text-center text-sm text-slate-500">
                Loading events…
              </div>
            ) : listError ? (
              <div className="rounded-2xl border border-red-200 bg-red-50 px-6 py-10 text-center text-sm text-red-700">
                {listError}
              </div>
            ) : events.length === 0 ? (
              <div className="rounded-2xl border border-dashed border-slate-300 bg-white px-6 py-16 text-center">
                <p className="text-base font-semibold text-slate-900">
                  No events yet
                </p>
                <p className="mt-1 text-sm text-slate-500">
                  Create your first event to start collecting RSVPs.
                </p>
                <button
                  type="button"
                  onClick={() => setView({ name: 'create' })}
                  className="mt-5 rounded-lg bg-amber-600 px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-amber-700"
                >
                  Create event
                </button>
              </div>
            ) : (
              <div className="grid gap-6 sm:grid-cols-2">
                {events.map((e) => (
                  <EventCard
                    key={e.id}
                    event={e}
                    onOpen={(id) => setView({ name: 'detail', eventId: id })}
                    onDelete={handleDelete}
                  />
                ))}
              </div>
            )}
          </>
        )}

        {view.name === 'create' && (
          <div className="mx-auto max-w-2xl">
            <h1 className="mb-6 text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
              Create an event
            </h1>
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
              <EventForm
                submitLabel="Create event"
                onSubmit={handleCreate}
                onCancel={() => setView({ name: 'list' })}
              />
            </div>
          </div>
        )}

        {view.name === 'edit' && (
          <div className="mx-auto max-w-2xl">
            <h1 className="mb-6 text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
              Edit event
            </h1>
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
              <EventForm
                submitLabel="Save changes"
                initial={{
                  title: view.event.title,
                  description: view.event.description,
                  starts_at: view.event.starts_at,
                  location: view.event.location,
                  capacity: view.event.capacity,
                }}
                onSubmit={handleUpdate}
                onCancel={() =>
                  setView({ name: 'detail', eventId: view.event.id })
                }
              />
            </div>
          </div>
        )}

        {view.name === 'detail' && (
          <EventDetail
            eventId={view.eventId}
            refreshKey={refreshKey}
            onBack={() => setView({ name: 'list' })}
            onEdit={(event) => setView({ name: 'edit', event })}
            onDeleted={() => setView({ name: 'list' })}
          />
        )}
      </main>
    </div>
  );
}
