import { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import {
  ArrowLeft,
  CalendarDays,
  MapPin,
  Pencil,
  Trash2,
  Users,
} from 'lucide-react';
import { supabase } from '@/lib/supabase';
import { isValidEmail } from '@/lib/validation';
import {
  countYes,
  findExistingRsvp,
  isMalformedIdError,
  normalizeEmail,
  rsvpErrorMessage,
  wouldExceedCapacity,
  EVENT_FULL_MESSAGE,
} from '@/lib/rsvp';
import type { Event, Rsvp } from '@/types';
import {
  Spinner,
  ErrorNote,
  CountBadge,
  RsvpList,
  FieldError,
} from '@/components/ui';

function formatDate(iso: string) {
  return new Date(iso).toLocaleString(undefined, {
    weekday: 'long',
    year: 'numeric',
    month: 'long',
    day: 'numeric',
    hour: 'numeric',
    minute: '2-digit',
  });
}

export default function EventDetail() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();

  const [event, setEvent] = useState<Event | null>(null);
  const [rsvps, setRsvps] = useState<Rsvp[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [notFound, setNotFound] = useState(false);

  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [status, setStatus] = useState<'yes' | 'no'>('yes');
  const [formError, setFormError] = useState<string | null>(null);
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [submitting, setSubmitting] = useState(false);
  const [successNote, setSuccessNote] = useState<string | null>(null);
  const [deleting, setDeleting] = useState(false);

  async function loadEvent() {
    if (!id) return;
    const [eventRes, rsvpRes] = await Promise.all([
      supabase.from('events').select('*').eq('id', id).maybeSingle(),
      supabase
        .from('rsvps')
        .select('*')
        .eq('event_id', id)
        .order('created_at', { ascending: true }),
    ]);

    if (isMalformedIdError(eventRes.error)) {
      // e.g. /events/not-a-uuid: treat as "not found", not as a retryable error.
      setNotFound(true);
      setLoading(false);
      return;
    }
    if (eventRes.error || rsvpRes.error) {
      setLoadError('Could not load this event. Please try again.');
      setLoading(false);
      return;
    }
    if (!eventRes.data) {
      setNotFound(true);
      setLoading(false);
      return;
    }
    setEvent(eventRes.data as Event);
    setRsvps((rsvpRes.data ?? []) as Rsvp[]);
    setLoading(false);
  }

  useEffect(() => {
    loadEvent();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  if (loading) return <Spinner label="Loading event…" />;

  if (notFound) {
    return (
      <div className="space-y-4">
        <ErrorNote message="This event could not be found. It may have been deleted." />
        <Link
          to="/"
          className="inline-flex items-center gap-1.5 text-sm font-medium text-teal-700"
        >
          <ArrowLeft className="w-4 h-4" /> Back to all events
        </Link>
      </div>
    );
  }

  if (loadError || !event) {
    return (
      <div className="space-y-4">
        <ErrorNote message={loadError ?? 'Something went wrong.'} />
        <Link
          to="/"
          className="inline-flex items-center gap-1.5 text-sm font-medium text-teal-700"
        >
          <ArrowLeft className="w-4 h-4" /> Back to all events
        </Link>
      </div>
    );
  }

  const yesCount = countYes(rsvps);
  const isFull = yesCount >= event.capacity;

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setFormError(null);
    setSuccessNote(null);

    const errors: Record<string, string> = {};
    if (!name.trim()) errors.name = 'Please enter your name.';
    if (!email.trim()) {
      errors.email = 'Please enter your email address.';
    } else if (!isValidEmail(email)) {
      errors.email = 'That email address does not look right.';
    }
    setFieldErrors(errors);
    if (Object.keys(errors).length > 0) return;

    if (!id) return;

    // If this email already RSVP'd, update their existing response instead of adding a duplicate.
    const existing = findExistingRsvp(rsvps, email);

    // Fast client-side pre-check; the database trigger is the source of truth.
    if (
      wouldExceedCapacity({
        existingStatus: existing?.status ?? null,
        newStatus: status,
        yesCount,
        capacity: event!.capacity,
      })
    ) {
      setFormError(EVENT_FULL_MESSAGE);
      return;
    }

    setSubmitting(true);
    const { error: saveErr } = existing
      ? await supabase
          .from('rsvps')
          .update({ status, attendee_name: name.trim() })
          .eq('id', existing.id)
      : await supabase.from('rsvps').insert({
          event_id: id,
          attendee_name: name.trim(),
          email: normalizeEmail(email),
          status,
        });
    setSubmitting(false);

    if (saveErr) {
      setFormError(rsvpErrorMessage(saveErr));
      // Our view of the RSVPs may be stale (e.g. someone else took the last spot).
      await loadEvent();
      return;
    }

    if (existing) {
      setSuccessNote(
        status === 'yes'
          ? "You're on the list! Your RSVP has been updated."
          : 'Your response was updated.'
      );
    } else {
      setSuccessNote(
        status === 'yes'
          ? "You're on the list! See you there."
          : 'Thanks for letting us know.'
      );
    }

    setName('');
    setEmail('');
    await loadEvent();
  }

  async function handleDelete() {
    if (!id || !event) return;
    const confirmed = window.confirm(
      `Delete "${event.title}" and all of its RSVPs? This cannot be undone.`
    );
    if (!confirmed) return;
    setDeleting(true);
    const { error: delErr } = await supabase.from('events').delete().eq('id', id);
    setDeleting(false);
    if (delErr) {
      setFormError('Could not delete the event. Please try again.');
      return;
    }
    navigate('/');
  }

  return (
    <div className="space-y-8">
      <Link
        to="/"
        className="inline-flex items-center gap-1.5 text-sm font-medium text-neutral-600 hover:text-neutral-900 transition-colors"
      >
        <ArrowLeft className="w-4 h-4" /> All events
      </Link>

      <div className="rounded-xl border border-neutral-200 bg-white p-6">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="min-w-0">
            <h1 className="text-2xl font-semibold tracking-tight text-neutral-900">
              {event.title}
            </h1>
            {event.description && (
              <p className="mt-2 text-neutral-600 leading-relaxed">
                {event.description}
              </p>
            )}
            <div className="mt-4 flex flex-wrap items-center gap-x-5 gap-y-2 text-sm text-neutral-600">
              <span className="inline-flex items-center gap-1.5">
                <CalendarDays className="w-4 h-4 text-neutral-400" />
                {formatDate(event.starts_at)}
              </span>
              <span className="inline-flex items-center gap-1.5">
                <MapPin className="w-4 h-4 text-neutral-400" />
                {event.location}
              </span>
            </div>
          </div>
          <div className="flex items-center gap-2 shrink-0">
            <Link
              to={`/events/${event.id}/edit`}
              className="inline-flex items-center gap-1.5 rounded-lg border border-neutral-200 px-3 py-2 text-sm font-medium text-neutral-700 hover:bg-neutral-50 transition-colors"
            >
              <Pencil className="w-4 h-4" /> Edit
            </Link>
            <button
              type="button"
              onClick={handleDelete}
              disabled={deleting}
              className="inline-flex items-center gap-1.5 rounded-lg border border-red-200 px-3 py-2 text-sm font-medium text-red-600 hover:bg-red-50 transition-colors disabled:opacity-50"
            >
              <Trash2 className="w-4 h-4" /> Delete
            </button>
          </div>
        </div>

        <div className="mt-6 flex items-center gap-4">
          <CountBadge yes={yesCount} capacity={event.capacity} />
          {isFull && (
            <span className="text-sm font-medium text-red-600">Event full</span>
          )}
        </div>
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        <section className="rounded-xl border border-neutral-200 bg-white p-6">
          <h2 className="font-semibold text-lg text-neutral-900 flex items-center gap-2">
            <Users className="w-5 h-5 text-teal-600" />
            RSVP to this event
          </h2>

          {successNote && (
            <div className="mt-4 rounded-lg border border-teal-200 bg-teal-50 px-4 py-3 text-sm text-teal-800">
              {successNote}
            </div>
          )}
          {formError && <div className="mt-4"><ErrorNote message={formError} /></div>}
          {isFull && !formError && !successNote && (
            <div className="mt-4 rounded-lg border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-800">
              Event full — no more "yes" RSVPs can be accepted, but you can still
              respond "no".
            </div>
          )}

          <form onSubmit={handleSubmit} className="mt-4 space-y-4" noValidate>
            <div>
              <label htmlFor="rsvp-name" className="block text-sm font-medium text-neutral-700">
                Your name
              </label>
              <input
                id="rsvp-name"
                type="text"
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="Jane Doe"
                className="mt-1 block w-full rounded-lg border border-neutral-300 px-3 py-2 text-sm focus:border-teal-500 focus:ring-2 focus:ring-teal-100 outline-none transition-colors"
              />
              {fieldErrors.name && <FieldError message={fieldErrors.name} />}
            </div>

            <div>
              <label htmlFor="rsvp-email" className="block text-sm font-medium text-neutral-700">
                Email
              </label>
              <input
                id="rsvp-email"
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="jane@example.com"
                className="mt-1 block w-full rounded-lg border border-neutral-300 px-3 py-2 text-sm focus:border-teal-500 focus:ring-2 focus:ring-teal-100 outline-none transition-colors"
              />
              {fieldErrors.email && <FieldError message={fieldErrors.email} />}
              <p className="mt-1 text-xs text-neutral-500">
                If you've already RSVP'd with this email, your response will be updated.
              </p>
            </div>

            <div className="flex gap-3">
              <button
                type="submit"
                onClick={() => setStatus('yes')}
                disabled={submitting}
                className={`flex-1 rounded-lg px-4 py-2.5 text-sm font-medium transition-colors disabled:opacity-50 ${
                  status === 'yes'
                    ? 'bg-teal-600 text-white hover:bg-teal-700'
                    : 'border border-neutral-300 text-neutral-700 hover:bg-neutral-50'
                }`}
              >
                Yes, I'll be there
              </button>
              <button
                type="submit"
                onClick={() => setStatus('no')}
                disabled={submitting}
                className={`flex-1 rounded-lg px-4 py-2.5 text-sm font-medium transition-colors disabled:opacity-50 ${
                  status === 'no'
                    ? 'bg-neutral-700 text-white hover:bg-neutral-800'
                    : 'border border-neutral-300 text-neutral-700 hover:bg-neutral-50'
                }`}
              >
                No, I can't make it
              </button>
            </div>
          </form>
        </section>

        <section className="rounded-xl border border-neutral-200 bg-white p-6">
          <h2 className="font-semibold text-lg text-neutral-900">
            Responses ({rsvps.length})
          </h2>
          <RsvpList rsvps={rsvps} />
        </section>
      </div>
    </div>
  );
}
