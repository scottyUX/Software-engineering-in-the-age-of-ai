import { useEffect, useRef, useState } from 'react';
import { ArrowLeft, CalendarDays, MapPin, Pencil, Trash2, Users } from 'lucide-react';
import type { Event, Rsvp, RsvpStatus } from '@/lib/types';
import { formatDateTime, yesCount } from '@/lib/utils';
import { getEvent, upsertRsvp } from '@/lib/api';
import RsvpForm from './RsvpForm';

interface EventDetailProps {
  eventId: string;
  onBack: () => void;
  onEdit: (event: Event) => void;
  onDeleted: () => void;
  refreshKey: number;
}

export default function EventDetail({
  eventId,
  onBack,
  onEdit,
  onDeleted,
  refreshKey,
}: EventDetailProps) {
  const [event, setEvent] = useState<Event | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [rsvpSuccess, setRsvpSuccess] = useState<string | null>(null);
  const [confirmDelete, setConfirmDelete] = useState(false);
  // Bumped after every RSVP attempt so the count and attendee list are re-read
  // from the database (the generated code never refetched after an RSVP).
  const [reloadTick, setReloadTick] = useState(0);
  const loadedId = useRef<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    // Show the spinner only for a different event; a refetch of the same event
    // keeps the page (and the RSVP form's messages) on screen.
    if (loadedId.current !== eventId) setLoading(true);
    setLoadError(null);
    (async () => {
      const { data, error } = await getEvent(eventId);
      if (cancelled) return;
      if (error) {
        setLoadError('We could not load this event. Please try again.');
      } else if (!data) {
        setLoadError('This event does not exist (it may have been deleted).');
      } else {
        setEvent(data);
        loadedId.current = eventId;
      }
      setLoading(false);
    })();
    return () => {
      cancelled = true;
    };
  }, [eventId, refreshKey, reloadTick]);

  async function submitRsvp(
    id: string,
    name: string,
    email: string,
    status: RsvpStatus
  ): Promise<string | null> {
    setRsvpSuccess(null);
    const error = await upsertRsvp(id, name, email, status);
    setReloadTick((t) => t + 1);
    return error;
  }

  if (loading) {
    return (
      <div className="py-24 text-center text-sm text-slate-500">Loading event…</div>
    );
  }

  if (loadError || !event) {
    return (
      <div className="rounded-2xl border border-red-200 bg-red-50 px-6 py-10 text-center">
        <p className="text-sm text-red-700">{loadError ?? 'Event not found.'}</p>
        <button
          type="button"
          onClick={onBack}
          className="mt-4 rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100"
        >
          Back to events
        </button>
      </div>
    );
  }

  const yes = yesCount(event);
  const full = event.capacity > 0 && yes >= event.capacity;
  const barPct =
    event.capacity > 0 ? Math.min(100, (yes / event.capacity) * 100) : 0;
  const attending = event.rsvps ?? [];

  return (
    <div className="space-y-8">
      <button
        type="button"
        onClick={onBack}
        className="flex items-center gap-1.5 text-sm font-medium text-slate-600 transition hover:text-slate-900"
      >
        <ArrowLeft className="h-4 w-4" />
        All events
      </button>

      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <h2 className="text-2xl font-bold text-slate-900 sm:text-3xl">
              {event.title}
            </h2>
            {event.description && (
              <p className="mt-3 max-w-2xl leading-relaxed text-slate-600">
                {event.description}
              </p>
            )}
          </div>
          <div className="flex gap-2">
            <button
              type="button"
              onClick={() => onEdit(event)}
              className="flex items-center gap-1.5 rounded-lg border border-slate-300 px-3 py-2 text-sm font-medium text-slate-700 transition hover:bg-slate-100"
            >
              <Pencil className="h-4 w-4" />
              Edit
            </button>
            {confirmDelete ? (
              <span className="flex items-center gap-2 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">
                Delete event?
                <button
                  type="button"
                  onClick={onDeleted}
                  className="font-bold hover:underline"
                >
                  Yes
                </button>
                <button
                  type="button"
                  onClick={() => setConfirmDelete(false)}
                  className="font-bold text-slate-500 hover:underline"
                >
                  No
                </button>
              </span>
            ) : (
              <button
                type="button"
                onClick={() => setConfirmDelete(true)}
                className="flex items-center gap-1.5 rounded-lg border border-red-200 px-3 py-2 text-sm font-medium text-red-600 transition hover:bg-red-50"
              >
                <Trash2 className="h-4 w-4" />
                Delete
              </button>
            )}
          </div>
        </div>

        <div className="mt-6 flex flex-wrap gap-6 text-sm text-slate-700">
          <p className="flex items-center gap-2">
            <CalendarDays className="h-4 w-4 text-amber-600" />
            {formatDateTime(event.starts_at)}
          </p>
          <p className="flex items-center gap-2">
            <MapPin className="h-4 w-4 text-amber-600" />
            {event.location}
          </p>
          <p className="flex items-center gap-2">
            <Users className="h-4 w-4 text-amber-600" />
            <span className="font-semibold">
              {yes} {event.capacity > 0 ? `of ${event.capacity}` : ''}
            </span>
            going
          </p>
        </div>

        {event.capacity > 0 && (
          <div className="mt-4 max-w-md">
            <div className="h-2 w-full overflow-hidden rounded-full bg-slate-100">
              <div
                className={`h-full rounded-full transition-all ${
                  full ? 'bg-red-500' : 'bg-emerald-500'
                }`}
                style={{ width: `${barPct}%` }}
              />
            </div>
            {full && (
              <p className="mt-2 text-sm font-semibold text-red-600">
                Event full — no more yes RSVPs can be accepted.
              </p>
            )}
          </div>
        )}
      </div>

      <div className="grid gap-8 lg:grid-cols-[1fr_1fr]">
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <h3 className="text-lg font-semibold text-slate-900">RSVP to this event</h3>
          {rsvpSuccess && (
            <div className="mt-3 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-700">
              {rsvpSuccess}
            </div>
          )}
          {full ? (
            <div className="mt-4 rounded-lg border border-amber-200 bg-amber-50 px-4 py-6 text-center">
              <p className="text-base font-bold text-amber-800">Event full</p>
              <p className="mt-1 text-sm text-amber-700">
                This event has reached its capacity of {event.capacity}. You can
                still RSVP "no" to let the host know you can't come.
              </p>
            </div>
          ) : null}
          <div className="mt-4">
            <RsvpForm
              eventId={event.id}
              onSubmit={submitRsvp}
              onSuccess={(status) =>
                setRsvpSuccess(
                  status === 'yes'
                    ? "You're on the list! See you there."
                    : 'RSVP saved — sorry you can’t make it.'
                )
              }
            />
          </div>
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <h3 className="text-lg font-semibold text-slate-900">
            Who's coming ({yes} yes)
          </h3>
          {attending.length === 0 ? (
            <p className="mt-3 text-sm text-slate-500">
              No RSVPs yet — be the first!
            </p>
          ) : (
            <ul className="mt-4 divide-y divide-slate-100">
              {attending.map((r: Rsvp) => (
                <li key={r.id} className="flex items-center justify-between py-2.5">
                  <div>
                    <p className="text-sm font-medium text-slate-900">
                      {r.attendee_name}
                    </p>
                    <p className="text-xs text-slate-500">{r.attendee_email}</p>
                  </div>
                  <span
                    className={`rounded-full px-2.5 py-1 text-xs font-semibold ${
                      r.status === 'yes'
                        ? 'bg-emerald-100 text-emerald-700'
                        : 'bg-slate-100 text-slate-600'
                    }`}
                  >
                    {r.status === 'yes' ? 'Going' : 'Not going'}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </div>
  );
}
