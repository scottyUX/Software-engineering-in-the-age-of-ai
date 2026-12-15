import { useState } from 'react';
import { Check, CalendarDays, MapPin, Pencil, Trash2, AlertTriangle } from 'lucide-react';
import type { Event, Rsvp, RsvpStatus } from '@/types';
import { formatEventDate, isUpcoming, countRsvps, isEventFull, STATUS_OPTIONS } from '@/lib/format';

interface Props {
  event: Event;
  rsvps: Rsvp[];
  onSubmit: (rsvp: { name: string; email: string; status: RsvpStatus }) => Promise<string | null>;
  onEdit: () => void;
  onDelete: () => Promise<void>;
  onBack: () => void;
}

const STATUS_STYLES: Record<RsvpStatus, string> = {
  yes: 'bg-emerald-100 text-emerald-800',
  no: 'bg-rose-100 text-rose-800',
};

const STATUS_LABELS: Record<RsvpStatus, string> = {
  yes: 'Going',
  no: 'Not going',
};

const inputClasses =
  'w-full rounded-lg border border-slate-300 px-3.5 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-slate-900 focus:border-slate-900 transition';

export default function EventDetail({ event, rsvps, onSubmit, onEdit, onDelete, onBack }: Props) {
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [status, setStatus] = useState<RsvpStatus>('yes');
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [deleting, setDeleting] = useState(false);

  const counts = countRsvps(rsvps);
  const full = isEventFull(event, counts.attending);
  const spotsLeft = event.capacity > 0 ? Math.max(event.capacity - counts.attending, 0) : null;

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setSuccess(false);
    if (!name.trim()) {
      setError('Please enter your name.');
      return;
    }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) {
      setError('Please enter a valid email address.');
      return;
    }
    setSaving(true);
    const err = await onSubmit({ name: name.trim(), email: email.trim(), status });
    setSaving(false);
    if (err) {
      setError(err);
    } else {
      setSuccess(true);
    }
  }

  async function handleDelete() {
    setDeleting(true);
    await onDelete();
    setDeleting(false);
  }

  return (
    <div className="space-y-8">
      <button
        onClick={onBack}
        className="text-sm font-medium text-slate-600 hover:text-slate-900 transition-colors"
      >
        ← Back to events
      </button>

      <div className="bg-white rounded-2xl shadow-sm ring-1 ring-slate-200 p-6 sm:p-8">
        <div className="flex items-start justify-between gap-4 flex-wrap">
          <div>
            <span
              className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-medium ${
                isUpcoming(event) ? 'bg-emerald-100 text-emerald-800' : 'bg-slate-100 text-slate-600'
              }`}
            >
              <CalendarDays size={12} />
              {isUpcoming(event) ? 'Upcoming' : 'Past event'}
            </span>
            <h1 className="mt-3 text-3xl font-bold text-slate-900 tracking-tight">{event.title}</h1>
          </div>
          <div className="flex gap-2">
            <button
              onClick={onEdit}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 transition-colors"
            >
              <Pencil size={14} /> Edit
            </button>
            {confirmDelete ? (
              <span className="inline-flex items-center gap-2 rounded-lg bg-rose-50 border border-rose-200 pl-3 pr-1.5 py-1.5 text-sm text-rose-800">
                <AlertTriangle size={14} />
                Delete this event?
                <button
                  onClick={handleDelete}
                  disabled={deleting}
                  className="rounded-md bg-rose-600 px-2.5 py-1 text-xs font-semibold text-white hover:bg-rose-700 transition-colors disabled:opacity-60"
                >
                  {deleting ? 'Deleting…' : 'Yes, delete'}
                </button>
                <button
                  onClick={() => setConfirmDelete(false)}
                  className="rounded-md px-2 py-1 text-xs font-medium text-rose-700 hover:bg-rose-100 transition-colors"
                >
                  Cancel
                </button>
              </span>
            ) : (
              <button
                onClick={() => setConfirmDelete(true)}
                className="inline-flex items-center gap-1.5 rounded-lg border border-rose-200 bg-white px-3 py-2 text-sm font-medium text-rose-600 hover:bg-rose-50 transition-colors"
              >
                <Trash2 size={14} /> Delete
              </button>
            )}
          </div>
        </div>

        {event.description && (
          <p className="mt-4 text-slate-600 leading-relaxed">{event.description}</p>
        )}

        <div className="mt-6 grid gap-3 sm:grid-cols-2">
          <div className="flex items-start gap-3 rounded-xl bg-slate-50 p-4">
            <CalendarDays className="text-slate-400 mt-0.5 shrink-0" size={18} />
            <div>
              <div className="text-xs font-medium text-slate-500 uppercase tracking-wide">When</div>
              <div className="text-sm font-medium text-slate-900 mt-0.5">{formatEventDate(event.starts_at)}</div>
            </div>
          </div>
          <div className="flex items-start gap-3 rounded-xl bg-slate-50 p-4">
            <MapPin className="text-slate-400 mt-0.5 shrink-0" size={18} />
            <div>
              <div className="text-xs font-medium text-slate-500 uppercase tracking-wide">Where</div>
              <div className="text-sm font-medium text-slate-900 mt-0.5">{event.location}</div>
            </div>
          </div>
        </div>
      </div>

      <div className="grid gap-8 lg:grid-cols-[1fr_1.2fr]">
        <div className="bg-white rounded-2xl shadow-sm ring-1 ring-slate-200 p-6 sm:p-8 h-fit">
          <h2 className="text-lg font-semibold text-slate-900">Will you attend?</h2>
          <p className="mt-1 text-sm text-slate-500">
            We'll email you if anything about the event changes. If you've already replied on this
            device, your reply will be updated.
          </p>
          {full && (
            <div className="mt-4 rounded-lg bg-amber-50 border border-amber-200 px-3 py-2.5 text-sm text-amber-800 font-medium">
              Event full — this event has reached its capacity of {event.capacity} attendees.
            </div>
          )}
          {success && (
            <div className="mt-4 flex items-start gap-2 rounded-lg bg-emerald-50 border border-emerald-200 px-3 py-2.5 text-sm text-emerald-800">
              <Check size={16} className="mt-0.5 shrink-0" />
              Your RSVP has been saved{status === 'yes' ? ' — see you there!' : '.'}
            </div>
          )}
          {error && (
            <div className="mt-4 rounded-lg bg-rose-50 border border-rose-200 px-3 py-2.5 text-sm text-rose-800">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="mt-5 space-y-4" noValidate>
            <div>
              <label htmlFor="name" className="block text-sm font-medium text-slate-700 mb-1.5">
                Full name
              </label>
              <input
                id="name"
                type="text"
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="Jane Doe"
                className={inputClasses}
              />
            </div>
            <div>
              <label htmlFor="email" className="block text-sm font-medium text-slate-700 mb-1.5">
                Email
              </label>
              <input
                id="email"
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="jane@example.com"
                className={inputClasses}
              />
              <p className="mt-1.5 text-xs text-slate-500">
                Your email is never shown publicly. If you've already replied with it and want to
                change your answer, use the same browser you replied from.
              </p>
            </div>
            <div>
              <span className="block text-sm font-medium text-slate-700 mb-1.5">Your reply</span>
              <div className="grid gap-2">
                {STATUS_OPTIONS.map((opt) => (
                  <button
                    key={opt.value}
                    type="button"
                    disabled={saving}
                    onClick={() => setStatus(opt.value)}
                    className={`rounded-lg border px-4 py-2.5 text-sm font-medium text-left transition-colors disabled:opacity-60 ${
                      status === opt.value
                        ? 'border-slate-900 bg-slate-900 text-white'
                        : 'border-slate-300 bg-white text-slate-700 hover:border-slate-400'
                    }`}
                  >
                    {opt.label}
                  </button>
                ))}
              </div>
            </div>
            <button
              type="submit"
              disabled={saving}
              className="w-full rounded-lg bg-slate-900 px-4 py-2.5 text-sm font-semibold text-white hover:bg-slate-800 focus:outline-none focus:ring-2 focus:ring-slate-900 focus:ring-offset-2 transition-colors disabled:opacity-60 disabled:cursor-not-allowed"
            >
              {saving ? 'Saving…' : 'Send RSVP'}
            </button>
          </form>
        </div>

        <div className="bg-white rounded-2xl shadow-sm ring-1 ring-slate-200 p-6 sm:p-8">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-semibold text-slate-900">Guest list</h2>
            <span className="text-sm text-slate-500">
              {rsvps.length} {rsvps.length === 1 ? 'reply' : 'replies'}
            </span>
          </div>

          {event.capacity > 0 && (
            <>
              <div className="mt-4 h-2 rounded-full bg-slate-100 overflow-hidden">
                <div
                  className={`h-full rounded-full transition-all ${full ? 'bg-amber-500' : 'bg-slate-900'}`}
                  style={{ width: `${Math.min((counts.attending / event.capacity) * 100, 100)}%` }}
                />
              </div>
              <div className="mt-2 flex items-center gap-4 text-xs text-slate-500">
                <span className="font-medium text-slate-900">
                  {counts.attending} yes / {event.capacity} capacity
                </span>
                <span>{counts.declined} not going</span>
                {spotsLeft !== null && !full && (
                  <span className="ml-auto">{spotsLeft} {spotsLeft === 1 ? 'spot' : 'spots'} left</span>
                )}
                {full && <span className="ml-auto font-medium text-amber-700">Event full</span>}
              </div>
            </>
          )}
          {event.capacity === 0 && (
            <div className="mt-2 text-xs text-slate-500">
              {counts.attending} going · {counts.declined} not going · unlimited capacity
            </div>
          )}

          <ul className="mt-5 divide-y divide-slate-100">
            {rsvps.map((rsvp) => (
              <li key={rsvp.id} className="flex items-center justify-between gap-3 py-3">
                <div className="min-w-0">
                  <div className="text-sm font-medium text-slate-900 truncate">{rsvp.name}</div>
                </div>
                <span
                  className={`shrink-0 rounded-full px-2.5 py-1 text-xs font-medium ${STATUS_STYLES[rsvp.status]}`}
                >
                  {STATUS_LABELS[rsvp.status]}
                </span>
              </li>
            ))}
            {rsvps.length === 0 && (
              <li className="py-8 text-center text-sm text-slate-500">
                No replies yet — be the first to RSVP.
              </li>
            )}
          </ul>
        </div>
      </div>
    </div>
  );
}
