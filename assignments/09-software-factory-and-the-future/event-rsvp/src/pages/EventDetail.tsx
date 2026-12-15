import { useCallback, useEffect, useState } from 'react';
import { ArrowLeft, Pencil, Trash2, Check, X, Users, AlertTriangle, CircleCheck } from 'lucide-react';
import EventMeta from '@/components/EventMeta';
import EventFormModal from '@/components/EventFormModal';
import Modal from '@/components/Modal';
import {
  fetchEvent,
  fetchRsvps,
  submitRsvp,
  deleteEvent,
  friendlyError,
  EMAIL_RE,
  type EventWithCounts,
  type PublicRsvp,
} from '@/lib/events';

type Props = {
  eventId: string;
  onBack: () => void;
  onEventDeleted: () => void;
};

type RsvpForm = { name: string; email: string };
type RsvpStatus = 'yes' | 'no';

const emptyRsvp: RsvpForm = { name: '', email: '' };

export default function EventDetail({ eventId, onBack, onEventDeleted }: Props) {
  const [event, setEvent] = useState<EventWithCounts | null>(null);
  const [rsvps, setRsvps] = useState<PublicRsvp[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);

  const [editOpen, setEditOpen] = useState(false);
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [deleting, setDeleting] = useState(false);

  const load = useCallback(async () => {
    setLoadError(null);
    try {
      const ev = await fetchEvent(eventId);
      if (!ev) {
        setLoadError('This event could not be found. It may have been deleted.');
        setEvent(null);
        setRsvps([]);
      } else {
        setEvent(ev);
        setRsvps(await fetchRsvps(eventId));
      }
    } catch (err) {
      setLoadError(friendlyError(err));
    } finally {
      setLoading(false);
    }
  }, [eventId]);

  useEffect(() => {
    setLoading(true);
    load();
  }, [load]);

  if (loading) {
    return (
      <div className="space-y-6 animate-pulse">
        <div className="h-4 w-24 rounded bg-stone-200" />
        <div className="h-8 w-2/3 rounded bg-stone-200" />
        <div className="h-24 rounded-xl bg-stone-100" />
        <div className="h-64 rounded-xl bg-stone-100" />
      </div>
    );
  }

  if (loadError || !event) {
    return (
      <div className="rounded-xl border border-red-100 bg-red-50 px-5 py-4 text-sm text-red-700">
        {loadError ?? 'Event not found.'}
        <div className="mt-3">
          <button onClick={onBack} className="font-medium underline underline-offset-2 hover:text-red-900">
            Back to all events
          </button>
        </div>
      </div>
    );
  }


  return (
    <div className="space-y-6">
      <button
        onClick={onBack}
        className="inline-flex items-center gap-1.5 text-sm font-medium text-stone-500 hover:text-stone-900 transition-colors"
      >
        <ArrowLeft className="h-4 w-4" />
        All events
      </button>

      <div className="rounded-xl border border-stone-200 bg-white p-6 shadow-sm">
        <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-4">
          <div className="min-w-0">
            <h1 className="text-2xl font-semibold tracking-tight text-stone-900">{event.title}</h1>
            {event.description && <p className="mt-2 text-sm leading-relaxed text-stone-600">{event.description}</p>}
          </div>
          <div className="flex gap-2 shrink-0">
            <button
              onClick={() => setEditOpen(true)}
              className="inline-flex items-center gap-1.5 rounded-lg border border-stone-300 px-3 py-2 text-sm font-medium text-stone-700 hover:bg-stone-50 transition-colors"
            >
              <Pencil className="h-3.5 w-3.5" /> Edit
            </button>
            <button
              onClick={() => setDeleteOpen(true)}
              className="inline-flex items-center gap-1.5 rounded-lg border border-red-200 px-3 py-2 text-sm font-medium text-red-600 hover:bg-red-50 transition-colors"
            >
              <Trash2 className="h-3.5 w-3.5" /> Delete
            </button>
          </div>
        </div>
        <div className="mt-5">
          <EventMeta
            startsAt={event.starts_at}
            location={event.location}
            yesCount={event.yes_count}
            capacity={event.capacity}
          />
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-5">
        <div className="lg:col-span-2">
          <RsvpFormPanel event={event} onSubmitted={load} />
        </div>
        <div className="lg:col-span-3">
          <RsvpList rsvps={rsvps} yesCount={event.yes_count} rsvpCount={event.rsvp_count} />
        </div>
      </div>

      <EventFormModal
        open={editOpen}
        onClose={() => setEditOpen(false)}
        onSaved={load}
        event={event}
      />

      <Modal open={deleteOpen} onClose={() => setDeleteOpen(false)} title="Delete event?">
        <p className="text-sm leading-relaxed text-stone-600">
          This will permanently delete <span className="font-medium text-stone-900">{event.title}</span> and all of its
          RSVPs. This cannot be undone.
        </p>
        <div className="mt-6 flex justify-end gap-3">
          <button
            onClick={() => setDeleteOpen(false)}
            className="rounded-lg px-4 py-2.5 text-sm font-medium text-stone-600 hover:bg-stone-100 transition-colors"
          >
            Cancel
          </button>
          <button
            onClick={async () => {
              setDeleting(true);
              try {
                await deleteEvent(event.id);
                onEventDeleted();
              } catch (err) {
                setDeleteOpen(false);
                setLoadError(friendlyError(err));
              } finally {
                setDeleting(false);
              }
            }}
            disabled={deleting}
            className="rounded-lg bg-red-600 px-5 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-red-700 disabled:opacity-60 disabled:cursor-not-allowed transition-colors"
          >
            {deleting ? 'Deleting…' : 'Delete event'}
          </button>
        </div>
      </Modal>
    </div>
  );
}

function RsvpFormPanel({ event, onSubmitted }: { event: EventWithCounts; onSubmitted: () => Promise<void> | void }) {
  const isFull = event.yes_count >= event.capacity;
  const [form, setForm] = useState<RsvpForm>(emptyRsvp);
  const [choice, setChoice] = useState<RsvpStatus | null>(null);
  const [fieldErrors, setFieldErrors] = useState<Partial<Record<keyof RsvpForm, string>>>({});
  const [statusError, setStatusError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const set = (key: keyof RsvpForm, value: string) => {
    setForm((f) => ({ ...f, [key]: value }));
    setFieldErrors((e) => ({ ...e, [key]: undefined }));
  };

  const pick = (status: RsvpStatus) => {
    setChoice(status);
    setStatusError(null);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSuccess(null);
    setStatusError(null);

    const errors: Partial<Record<keyof RsvpForm, string>> = {};
    if (!form.name.trim()) errors.name = 'Please enter your name.';
    if (!form.email.trim()) errors.email = 'Please enter your email.';
    else if (!EMAIL_RE.test(form.email.trim())) errors.email = 'That email address does not look valid.';
    if (!choice) setStatusError('Please choose Yes or No.');

    setFieldErrors(errors);
    if (Object.keys(errors).length > 0 || !choice) return;

    setSubmitting(true);
    try {
      await submitRsvp(event.id, { name: form.name.trim(), email: form.email.trim().toLowerCase(), status: choice });
      setSuccess(
        choice === 'yes'
          ? "You're in! Your RSVP has been saved."
          : 'Thanks for letting us know — your response has been saved.'
      );
      setForm(emptyRsvp);
      setChoice(null);
      await onSubmitted();
    } catch (err) {
      setStatusError(friendlyError(err));
    } finally {
      setSubmitting(false);
    }
  };

  const inputClass = (hasError?: string) =>
    `w-full rounded-lg border px-3.5 py-2.5 text-sm text-stone-900 placeholder:text-stone-400 outline-none transition-colors focus:ring-2 focus:ring-emerald-500/30 focus:border-emerald-500 ${
      hasError ? 'border-red-400 bg-red-50/40' : 'border-stone-300 bg-white'
    }`;

  return (
    <form
      onSubmit={handleSubmit}
      noValidate
      className="rounded-xl border border-stone-200 bg-white p-6 shadow-sm space-y-5 h-fit"
    >
      <h2 className="font-semibold text-stone-900">Will you attend?</h2>

      {isFull && (
        <div className="flex items-start gap-2.5 rounded-lg bg-amber-50 border border-amber-200 px-3.5 py-3 text-sm text-amber-800">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>
            <span className="font-semibold">Event full.</span> All {event.capacity} spots are taken, so new "yes" RSVPs
            are blocked. You can still respond "no".
          </span>
        </div>
      )}

      <div className="grid grid-cols-2 gap-3">
        <button
          type="button"
          onClick={() => pick('yes')}
          disabled={isFull}
          className={`flex flex-col items-center gap-1.5 rounded-xl border-2 px-4 py-4 text-sm font-semibold transition-all disabled:opacity-40 disabled:cursor-not-allowed ${
            choice === 'yes'
              ? 'border-emerald-600 bg-emerald-50 text-emerald-700'
              : 'border-stone-200 text-stone-600 hover:border-emerald-300 hover:bg-emerald-50/40'
          }`}
        >
          <Check className="h-5 w-5" />
          Yes, count me in
        </button>
        <button
          type="button"
          onClick={() => pick('no')}
          className={`flex flex-col items-center gap-1.5 rounded-xl border-2 px-4 py-4 text-sm font-semibold transition-all ${
            choice === 'no'
              ? 'border-stone-700 bg-stone-100 text-stone-800'
              : 'border-stone-200 text-stone-600 hover:border-stone-400 hover:bg-stone-50'
          }`}
        >
          <X className="h-5 w-5" />
          No, can't make it
        </button>
      </div>
      {statusError && <p className="text-xs text-red-600 -mt-2">{statusError}</p>}

      <div className="space-y-4">
        <div>
          <label htmlFor="rsvp-name" className="block text-sm font-medium text-stone-700 mb-1.5">Your name</label>
          <input
            id="rsvp-name"
            type="text"
            value={form.name}
            onChange={(e) => set('name', e.target.value)}
            placeholder="Jordan Smith"
            className={inputClass(fieldErrors.name)}
          />
          {fieldErrors.name && <p className="mt-1 text-xs text-red-600">{fieldErrors.name}</p>}
        </div>
        <div>
          <label htmlFor="rsvp-email" className="block text-sm font-medium text-stone-700 mb-1.5">Email</label>
          <input
            id="rsvp-email"
            type="email"
            value={form.email}
            onChange={(e) => set('email', e.target.value)}
            placeholder="you@example.com"
            className={inputClass(fieldErrors.email)}
          />
          {fieldErrors.email && <p className="mt-1 text-xs text-red-600">{fieldErrors.email}</p>}
          <p className="mt-1.5 text-xs text-stone-400">One RSVP per email — submitting again updates your response.</p>
        </div>
      </div>

      {success && (
        <p className="flex items-center gap-2 rounded-lg bg-emerald-50 border border-emerald-100 px-3.5 py-2.5 text-sm text-emerald-700">
          <CircleCheck className="h-4 w-4 shrink-0" />
          {success}
        </p>
      )}

      <button
        type="submit"
        disabled={submitting}
        className="w-full rounded-lg bg-emerald-600 px-5 py-3 text-sm font-semibold text-white shadow-sm hover:bg-emerald-700 disabled:opacity-60 disabled:cursor-not-allowed active:scale-[0.99] transition-all"
      >
        {submitting ? 'Saving…' : 'Send RSVP'}
      </button>
    </form>
  );
}

function RsvpList({ rsvps, yesCount, rsvpCount }: { rsvps: PublicRsvp[]; yesCount: number; rsvpCount: number }) {
  return (
    <div className="rounded-xl border border-stone-200 bg-white p-6 shadow-sm">
      <div className="flex items-center justify-between">
        <h2 className="font-semibold text-stone-900">RSVPs</h2>
        <span className="inline-flex items-center gap-1.5 text-sm text-stone-500">
          <Users className="h-4 w-4 text-stone-400" />
          {yesCount} yes · {rsvpCount - yesCount} no
        </span>
      </div>

      {rsvps.length === 0 ? (
        <p className="mt-6 rounded-lg border border-dashed border-stone-200 px-4 py-8 text-center text-sm text-stone-500">
          No RSVPs yet. Be the first to respond!
        </p>
      ) : (
        <ul className="mt-4 divide-y divide-stone-100">
          {rsvps.map((rsvp) => (
            <li key={rsvp.id} className="flex items-center justify-between gap-3 py-3">
              <div className="min-w-0">
                <p className="text-sm font-medium text-stone-900 truncate">{rsvp.attendee_name}</p>
              </div>
              {rsvp.status === 'yes' ? (
                <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 border border-emerald-100 px-2.5 py-1 text-xs font-semibold text-emerald-700">
                  <Check className="h-3 w-3" /> Going
                </span>
              ) : (
                <span className="inline-flex items-center gap-1 rounded-full bg-stone-100 border border-stone-200 px-2.5 py-1 text-xs font-semibold text-stone-500">
                  <X className="h-3 w-3" /> Not going
                </span>
              )}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
