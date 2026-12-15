import { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { CalendarDays, MapPin, Pencil, Trash2, Users, MailCheck, MailX, PartyPopper } from 'lucide-react';
import { api, ApiError, formatDateTime, formatDateTimeInput } from '@/lib/api';
import type { EventDetail } from '@/lib/api';
import EventForm from '@/components/EventForm';
import ConfirmDeleteModal from '@/components/ConfirmDeleteModal';

export default function EventDetailPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [data, setData] = useState<EventDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [mode, setMode] = useState<'view' | 'edit'>('view');
  const [showDelete, setShowDelete] = useState(false);

  // RSVP form state
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [rsvpError, setRsvpError] = useState('');
  const [rsvpSuccess, setRsvpSuccess] = useState('');
  const [busy, setBusy] = useState<'yes' | 'no' | null>(null);

  function load() {
    if (!id) return;
    api
      .getEvent(id)
      .then((res) => {
        setData(res);
        setError('');
      })
      .catch(() => setError('Could not load this event. It may have been deleted.'));
  }

  useEffect(() => {
    load();
    setLoading(false);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  if (loading) {
    return <div className="card mt-8 h-64 animate-pulse bg-stone-100" />;
  }

  if (error || !data) {
    return (
      <div className="mx-auto max-w-2xl">
        <div className="card mt-8 p-8 text-center">
          <p className="text-stone-700">{error || 'Event not found.'}</p>
          <a href="/events" className="btn-secondary mt-4">
            Back to events
          </a>
        </div>
      </div>
    );
  }

  const { event, rsvps } = data;
  const spotsLeft = Math.max(0, event.capacity - event.yesCount);
  const percent = Math.min(100, Math.round((event.yesCount / event.capacity) * 100));

  const submitRsvp = async (status: 'yes' | 'no') => {
    setRsvpError('');
    setRsvpSuccess('');
    const errors: Record<string, string> = {};
    if (!name.trim()) errors.name = 'Name is required.';
    if (!email.trim()) errors.email = 'Email is required.';
    else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim()))
      errors.email = 'Enter a valid email address.';
    setFieldErrors(errors);
    if (Object.keys(errors).length) return;

    setBusy(status);
    try {
      const res = await api.createRsvp(event.id, {
        name: name.trim(),
        email: email.trim(),
        status,
      });
      setData((prev) => (prev ? { ...prev, event: res.event, rsvps: [res.rsvp, ...prev.rsvps.filter((r) => r.email.toLowerCase() !== res.rsvp.email.toLowerCase())] } : prev));
      setRsvpSuccess(
        status === 'yes'
          ? "You're on the list! See you at the event."
          : "RSVP recorded — sorry you can't make it."
      );
    } catch (err) {
      if (err instanceof ApiError && Object.keys(err.fieldErrors).length) {
        setFieldErrors(err.fieldErrors);
      } else {
        setRsvpError(err instanceof ApiError ? err.message : 'Something went wrong. Please try again.');
      }
    } finally {
      setBusy(null);
    }
  };

  const handleDelete = async () => {
    await api.deleteEvent(event.id);
    navigate('/events');
  };

  return (
    <div className="mx-auto max-w-3xl">
      <a href="/events" className="text-sm font-medium text-teal-800 hover:text-teal-900">
        ← Back to events
      </a>

      {mode === 'edit' ? (
        <div className="mt-6">
          <h1 className="font-display text-3xl font-bold tracking-tight text-stone-900">
            Edit event
          </h1>
          <div className="card mt-8 p-6 sm:p-8">
            <EventForm
              initial={{
                title: event.title,
                description: event.description,
                dateTime: formatDateTimeInput(event.dateTime),
                location: event.location,
                capacity: event.capacity,
              }}
              submitLabel="Save changes"
              onSubmit={async (input) => {
                const res = await api.updateEvent(event.id, input);
                setData({ ...data, event: res.event });
                setMode('view');
              }}
            />
          </div>
        </div>
      ) : (
        <div className="mt-6">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div>
              <h1 className="font-display text-3xl font-bold tracking-tight text-stone-900">
                {event.title}
              </h1>
              <div className="mt-3 flex flex-wrap items-center gap-x-5 gap-y-1.5 text-sm text-stone-600">
                <span className="inline-flex items-center gap-1.5">
                  <CalendarDays className="h-4 w-4 text-stone-400" aria-hidden />
                  {formatDateTime(event.dateTime)}
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <MapPin className="h-4 w-4 text-stone-400" aria-hidden />
                  {event.location}
                </span>
              </div>
            </div>
            <div className="flex gap-2">
              <button className="btn-secondary" onClick={() => setMode('edit')}>
                <Pencil className="h-4 w-4" aria-hidden />
                Edit
              </button>
              <button className="btn-secondary text-red-600 hover:bg-red-50" onClick={() => setShowDelete(true)}>
                <Trash2 className="h-4 w-4" aria-hidden />
                Delete
              </button>
            </div>
          </div>

          {event.description && (
            <p className="mt-4 leading-relaxed text-stone-700">{event.description}</p>
          )}

          {/* Capacity */}
          <div className="card mt-8 p-6">
            <div className="flex items-center justify-between">
              <h2 className="inline-flex items-center gap-2 font-display text-lg font-semibold text-stone-900">
                <Users className="h-5 w-5 text-teal-800" aria-hidden />
                Capacity
              </h2>
              {event.isFull && (
                <span className="rounded-full bg-red-100 px-3 py-1 text-xs font-semibold text-red-700">
                  Event full
                </span>
              )}
            </div>
            <p className="mt-2 text-sm text-stone-600">
              <span className="font-semibold text-stone-900">{event.yesCount}</span> yes ·{' '}
              <span className="font-semibold text-stone-900">{event.noCount}</span> no ·{' '}
              {event.isFull
                ? 'no spots remaining'
                : `${spotsLeft} ${spotsLeft === 1 ? 'spot' : 'spots'} remaining`}
            </p>
            <div className="mt-3 h-2.5 w-full overflow-hidden rounded-full bg-stone-100">
              <div
                className={`h-full rounded-full transition-all duration-500 ${
                  event.isFull ? 'bg-red-500' : 'bg-teal-600'
                }`}
                style={{ width: `${percent}%` }}
              />
            </div>
          </div>

          {/* RSVP form */}
          <div className="card mt-6 p-6">
            <h2 className="font-display text-lg font-semibold text-stone-900">Will you attend?</h2>
            {rsvpSuccess ? (
              <div className="mt-4 rounded-lg border border-teal-200 bg-teal-50 px-4 py-3">
                <p className="inline-flex items-center gap-2 text-sm font-medium text-teal-800">
                  <PartyPopper className="h-4 w-4" aria-hidden />
                  {rsvpSuccess}
                </p>
              </div>
            ) : (
              <form
                className="mt-4 space-y-4"
                noValidate
                onSubmit={(e) => {
                  e.preventDefault();
                  submitRsvp('yes');
                }}
              >
                <div className="grid gap-4 sm:grid-cols-2">
                  <div>
                    <label htmlFor="rsvp-name" className="label">
                      Name <span className="text-red-500">*</span>
                    </label>
                    <input
                      id="rsvp-name"
                      type="text"
                      className={fieldErrors.name ? 'input input-error' : 'input'}
                      value={name}
                      onChange={(e) => setName(e.target.value)}
                      placeholder="Your full name"
                      maxLength={100}
                    />
                    {fieldErrors.name && <p className="field-error">{fieldErrors.name}</p>}
                  </div>
                  <div>
                    <label htmlFor="rsvp-email" className="label">
                      Email <span className="text-red-500">*</span>
                    </label>
                    <input
                      id="rsvp-email"
                      type="email"
                      className={fieldErrors.email ? 'input input-error' : 'input'}
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                      placeholder="you@example.com"
                      maxLength={254}
                    />
                    {fieldErrors.email && <p className="field-error">{fieldErrors.email}</p>}
                  </div>
                </div>

                {rsvpError && (
                  <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-700">
                    {rsvpError}
                  </div>
                )}

                <div className="flex flex-wrap gap-3">
                  <button
                    type="submit"
                    className="btn-primary"
                    disabled={busy !== null || (event.isFull && rsvps.every((r) => r.email.toLowerCase() !== email.trim().toLowerCase()))}
                  >
                    <MailCheck className="h-4 w-4" aria-hidden />
                    {busy === 'yes' ? 'Responding…' : 'Yes, count me in'}
                  </button>
                  <button
                    type="button"
                    className="btn-secondary"
                    disabled={busy !== null}
                    onClick={() => submitRsvp('no')}
                  >
                    <MailX className="h-4 w-4" aria-hidden />
                    {busy === 'no' ? 'Responding…' : 'No, can’t make it'}
                  </button>
                </div>
                {event.isFull && (
                  <p className="text-sm text-stone-500">
                    This event is at full capacity, so new “yes” RSVPs can’t be accepted.
                  </p>
                )}
              </form>
            )}
          </div>

          {/* RSVP list */}
          <div className="card mt-6 p-6">
            <h2 className="font-display text-lg font-semibold text-stone-900">
              RSVPs <span className="font-normal text-stone-500">({rsvps.length})</span>
            </h2>
            {rsvps.length === 0 ? (
              <p className="mt-2 text-sm text-stone-600">No RSVPs yet. Be the first!</p>
            ) : (
              <ul className="mt-4 divide-y divide-stone-100">
                {rsvps.map((r) => (
                  <li key={r.id} className="flex items-center justify-between gap-3 py-3">
                    <div>
                      <p className="text-sm font-medium text-stone-900">{r.name}</p>
                      <p className="text-sm text-stone-500">{r.email}</p>
                    </div>
                    <span
                      className={`rounded-full px-2.5 py-1 text-xs font-semibold ${
                        r.status === 'yes'
                          ? 'bg-teal-50 text-teal-800 ring-1 ring-inset ring-teal-200'
                          : 'bg-stone-100 text-stone-600 ring-1 ring-inset ring-stone-200'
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
      )}

      {showDelete && (
        <ConfirmDeleteModal
          title="Delete event?"
          message={`“${event.title}” and all of its RSVPs will be permanently deleted. This cannot be undone.`}
          onConfirm={handleDelete}
          onCancel={() => setShowDelete(false)}
        />
      )}
    </div>
  );
}
