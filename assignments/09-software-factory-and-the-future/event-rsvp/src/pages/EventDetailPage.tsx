import { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { CalendarDays, MapPin, Pencil, Trash2, Users, ArrowLeft, CheckCircle2, XCircle } from 'lucide-react';
import RsvpForm from '@/components/RsvpForm';
import { fetchEvent, deleteEvent } from '@/lib/data';
import { formatDateTime } from '@/lib/format';
import type { EventWithCounts, Rsvp } from '@/types';

export default function EventDetailPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [event, setEvent] = useState<EventWithCounts | null>(null);
  const [rsvps, setRsvps] = useState<Rsvp[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [deleting, setDeleting] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);

  const load = useCallback(async () => {
    if (!id) return;
    try {
      const result = await fetchEvent(id);
      if (!result) {
        setError('This event could not be found. It may have been removed.');
        return;
      }
      setEvent(result.event);
      setRsvps(result.rsvps);
      setError('');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not load this event.');
    }
  }, [id]);

  useEffect(() => {
    setLoading(true);
    load().finally(() => setLoading(false));
  }, [load]);

  async function handleDelete() {
    if (!id) return;
    setDeleting(true);
    try {
      await deleteEvent(id);
      navigate('/', { replace: true });
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not delete this event.');
      setDeleting(false);
    }
  }

  if (loading) {
    return <div className="h-96 animate-pulse rounded-xl bg-white shadow-sm" />;
  }

  if (!event) {
    return (
      <div className="rounded-xl border border-rose-200 bg-rose-50 px-5 py-4 text-sm text-rose-700">
        {error || 'This event could not be found.'}
        <Link to="/" className="ml-2 font-medium underline">Back to events</Link>
      </div>
    );
  }

  const isFull = event.yes_count >= event.capacity;
  const pct = Math.min(100, Math.round((event.yes_count / event.capacity) * 100));

  return (
    <div className="space-y-6">
      <Link to="/" className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-500 transition hover:text-slate-800">
        <ArrowLeft className="h-4 w-4" />
        All events
      </Link>

      <div className="grid gap-6 lg:grid-cols-5">
        <div className="space-y-6 lg:col-span-3">
          <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <h1 className="text-2xl font-bold text-slate-900">{event.title}</h1>
                <p className="mt-1 text-sm text-slate-500">{event.description}</p>
              </div>
              <div className="flex items-center gap-2">
                <Link
                  to={`/events/${event.id}/edit`}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-600 transition hover:bg-slate-50"
                >
                  <Pencil className="h-3.5 w-3.5" />
                  Edit
                </Link>
                {confirmDelete ? (
                  <span className="inline-flex items-center gap-2 rounded-lg border border-rose-200 bg-rose-50 px-3 py-1.5 text-xs text-rose-700">
                    Delete this event?
                    <button onClick={handleDelete} disabled={deleting} className="font-semibold text-rose-700 underline disabled:opacity-50">
                      {deleting ? 'Deleting…' : 'Yes'}
                    </button>
                    <button onClick={() => setConfirmDelete(false)} className="font-medium text-slate-500 hover:text-slate-700">
                      No
                    </button>
                  </span>
                ) : (
                  <button
                    onClick={() => setConfirmDelete(true)}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-600 transition hover:border-rose-200 hover:bg-rose-50 hover:text-rose-600"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                    Delete
                  </button>
                )}
              </div>
            </div>

            <dl className="mt-5 grid gap-3 sm:grid-cols-2">
              <div className="flex items-center gap-2.5 rounded-lg bg-slate-50 px-3.5 py-2.5 text-sm text-slate-700">
                <CalendarDays className="h-4 w-4 text-teal-600" />
                <dd>{formatDateTime(event.starts_at)}</dd>
              </div>
              <div className="flex items-center gap-2.5 rounded-lg bg-slate-50 px-3.5 py-2.5 text-sm text-slate-700">
                <MapPin className="h-4 w-4 text-teal-600" />
                <dd className="truncate">{event.location}</dd>
              </div>
            </dl>

            <div className="mt-5">
              <div className="flex items-center justify-between text-sm font-medium text-slate-600">
                <span className="inline-flex items-center gap-1.5">
                  <Users className="h-4 w-4 text-teal-600" />
                  {event.yes_count} attending
                </span>
                <span className={isFull ? 'text-rose-600' : 'text-slate-500'}>
                  {event.yes_count} / {event.capacity} {isFull && '· Event full'}
                </span>
              </div>
              <div className="mt-2 h-2 overflow-hidden rounded-full bg-slate-100">
                <div
                  className={`h-full rounded-full transition-all duration-500 ${isFull ? 'bg-rose-400' : 'bg-teal-500'}`}
                  style={{ width: `${pct}%` }}
                />
              </div>
            </div>

            {error && (
              <div className="mt-4 rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">{error}</div>
            )}
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
            <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500">Guest list</h2>
            {rsvps.length === 0 ? (
              <p className="mt-3 text-sm text-slate-500">No RSVPs yet. Be the first to respond.</p>
            ) : (
              <ul className="mt-3 divide-y divide-slate-100">
                {rsvps.map((rsvp) => (
                  <li key={rsvp.id} className="flex items-center justify-between gap-3 py-2.5">
                    <div className="min-w-0">
                      <p className="truncate text-sm font-medium text-slate-800">{rsvp.attendee_name}</p>
                      <p className="truncate text-xs text-slate-500">{rsvp.attendee_email}</p>
                    </div>
                    {rsvp.status === 'yes' ? (
                      <span className="inline-flex shrink-0 items-center gap-1 rounded-full bg-emerald-100 px-2.5 py-0.5 text-xs font-medium text-emerald-700">
                        <CheckCircle2 className="h-3.5 w-3.5" />
                        Going
                      </span>
                    ) : (
                      <span className="inline-flex shrink-0 items-center gap-1 rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-600">
                        <XCircle className="h-3.5 w-3.5" />
                        Not going
                      </span>
                    )}
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>

        <div className="lg:col-span-2">
          <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm lg:sticky lg:top-24">
            <h2 className="text-lg font-semibold text-slate-900">RSVP to this event</h2>
            <p className="mt-1 text-sm text-slate-500">
              {isFull
                ? 'This event has reached its capacity, so new “yes” responses are closed. You can still decline.'
                : 'Will you join us? Respond below and update your answer anytime.'}
            </p>
            <RsvpForm eventId={event.id} existingRsvps={rsvps} isFull={isFull} onDone={load} />
          </div>
        </div>
      </div>
    </div>
  );
}