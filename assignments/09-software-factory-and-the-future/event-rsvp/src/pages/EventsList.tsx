import { useEffect, useState } from 'react';
import { CalendarPlus, CalendarX2, MapPin, Users } from 'lucide-react';
import { supabase, EventRow } from '../lib/supabase';
import { formatDateTime } from '../lib/validation';
import { Button, ErrorNote, Spinner } from '../components/ui';

export default function EventsList({ onOpen, onCreate }: { onOpen: (id: string) => void; onCreate: () => void }) {
  const [events, setEvents] = useState<EventRow[]>([]);
  const [yesCounts, setYesCounts] = useState<Record<string, number>>({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    (async () => {
      setLoading(true);
      setError(null);
      const { data, error: err } = await supabase
        .from('events')
        .select('*')
        .order('starts_at', { ascending: true });
      if (err) {
        setError('We could not load the events. Please try again.');
        setLoading(false);
        return;
      }
      const rows = (data ?? []) as EventRow[];
      setEvents(rows);
      const ids = rows.map((r) => r.id);
      if (ids.length) {
        const { data: rsvps } = await supabase
          .from('rsvps')
          .select('event_id')
          .eq('status', 'yes')
          .in('event_id', ids);
        const counts: Record<string, number> = {};
        for (const r of (rsvps ?? []) as { event_id: string }[]) {
          counts[r.event_id] = (counts[r.event_id] ?? 0) + 1;
        }
        setYesCounts(counts);
      }
      setLoading(false);
    })();
  }, []);

  if (loading) return <Spinner label="Loading events…" />;
  if (error) return <ErrorNote message={error} />;

  return (
    <div>
      <div className="mb-6 flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">Events</h1>
          <p className="mt-1 text-sm text-slate-500">
            {events.length === 0
              ? 'No events yet — create the first one.'
              : `${events.length} event${events.length === 1 ? '' : 's'} scheduled`}
          </p>
        </div>
        <Button onClick={onCreate}>
          <CalendarPlus size={16} /> New event
        </Button>
      </div>

      {events.length === 0 ? (
        <div className="flex flex-col items-center gap-3 rounded-2xl border border-dashed border-slate-300 bg-white/60 px-6 py-16 text-center">
          <CalendarX2 size={40} className="text-slate-300" />
          <p className="font-medium text-slate-700">No events yet</p>
          <p className="max-w-xs text-sm text-slate-500">
            Create an event and share it so people can RSVP.
          </p>
          <Button onClick={onCreate} className="mt-2">
            <CalendarPlus size={16} /> Create event
          </Button>
        </div>
      ) : (
        <ul className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {events.map((ev) => {
            const yes = yesCounts[ev.id] ?? 0;
            const full = yes >= ev.capacity;
            return (
              <li key={ev.id}>
                <button
                  onClick={() => onOpen(ev.id)}
                  className="group h-full w-full rounded-2xl border border-slate-200 bg-white p-5 text-left shadow-sm transition hover:-translate-y-0.5 hover:border-teal-300 hover:shadow-md focus-visible:outline focus-visible:outline-2 focus-visible:outline-teal-500"
                >
                  <p className="text-sm font-medium text-teal-700">{formatDateTime(ev.starts_at)}</p>
                  <h3 className="mt-1.5 text-lg font-semibold text-slate-900 group-hover:text-teal-800">
                    {ev.title}
                  </h3>
                  {ev.description && (
                    <p className="mt-1 line-clamp-2 text-sm text-slate-500">{ev.description}</p>
                  )}
                  <div className="mt-4 flex flex-wrap items-center gap-x-4 gap-y-1 text-sm text-slate-600">
                    <span className="inline-flex items-center gap-1.5">
                      <MapPin size={15} className="text-slate-400" /> {ev.location}
                    </span>
                    <span
                      className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-medium ${
                        full ? 'bg-rose-50 text-rose-700' : 'bg-emerald-50 text-emerald-700'
                      }`}
                    >
                      <Users size={13} />
                      {full ? 'Event full' : `${yes} / ${ev.capacity} going`}
                    </span>
                  </div>
                </button>
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}
