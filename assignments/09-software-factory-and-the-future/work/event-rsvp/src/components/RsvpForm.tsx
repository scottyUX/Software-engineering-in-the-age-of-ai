import { useState } from 'react';
import { CheckCircle2, XCircle, Users } from 'lucide-react';
import { submitRsvp, EventFullError } from '@/lib/api';
import type { EventWithCounts, RsvpStatus } from '@/lib/types';

interface RsvpFormProps {
  event: EventWithCounts;
  onRsvpChanged: () => void;
}

const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export function RsvpForm({ event, onRsvpChanged }: RsvpFormProps) {
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [errors, setErrors] = useState<{ name?: string; email?: string }>({});
  const [submitError, setSubmitError] = useState('');
  const [success, setSuccess] = useState<RsvpStatus | null>(null);
  const [saving, setSaving] = useState(false);

  const isFull = event.yes_count >= event.capacity;

  const handleSubmit = async (status: RsvpStatus) => {
    setSubmitError('');
    setSuccess(null);

    const nextErrors: { name?: string; email?: string } = {};
    if (!name.trim()) nextErrors.name = 'Please enter your name.';
    if (!email.trim()) nextErrors.email = 'Please enter your email.';
    else if (!emailRegex.test(email.trim())) nextErrors.email = 'Please enter a valid email address.';
    setErrors(nextErrors);
    if (Object.keys(nextErrors).length > 0) return;

    if (status === 'yes' && isFull) {
      setSubmitError('This event is full — no more spots are available.');
      return;
    }

    setSaving(true);
    try {
      await submitRsvp(event.id, name.trim(), email.trim(), status);
      setSuccess(status);
      onRsvpChanged();
    } catch (err) {
      if (err instanceof EventFullError) {
        setSubmitError('This event is full — no more spots are available.');
      } else {
        setSubmitError(err instanceof Error ? err.message : 'Something went wrong. Please try again.');
      }
    } finally {
      setSaving(false);
    }
  };

  if (success) {
    return (
      <div
        role="status"
        className="flex items-start gap-3 rounded-2xl border border-teal-200 bg-teal-50 p-6"
      >
        <CheckCircle2 className="mt-0.5 h-6 w-6 shrink-0 text-teal-600" aria-hidden />
        <div>
          <p className="font-semibold text-teal-900">
            {success === 'yes' ? "You're on the list!" : 'RSVP received.'}
          </p>
          <p className="mt-1 text-sm text-teal-800">
            {success === 'yes'
              ? `Thanks, ${name.trim()} — we've saved your spot for ${event.title}.`
              : `Thanks for letting us know you can't make it, ${name.trim()}.`}
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-8 shadow-sm">
      <h2 className="inline-flex items-center gap-2 text-lg font-semibold text-slate-900">
        <Users className="h-5 w-5 text-teal-600" aria-hidden />
        Will you attend?
      </h2>

      {isFull ? (
        <div className="mt-4 flex items-start gap-3 rounded-xl border border-rose-200 bg-rose-50 p-4">
          <XCircle className="mt-0.5 h-5 w-5 shrink-0 text-rose-500" aria-hidden />
          <p className="text-sm text-rose-700">
            <span className="font-semibold">Event full.</span> All {event.capacity} spots have been
            claimed, so new "yes" RSVPs are closed. You can still RSVP "no" or check back later.
          </p>
        </div>
      ) : null}

      <div className="mt-4 grid gap-4 sm:grid-cols-2">
        <div>
          <label htmlFor="rsvp-name" className="mb-1.5 block text-sm font-medium text-slate-700">
            Your name <span className="text-rose-500">*</span>
          </label>
          <input
            id="rsvp-name"
            type="text"
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Jordan Smith"
            className={`w-full rounded-lg border px-3 py-2 text-sm text-slate-900 placeholder:text-slate-400 transition-colors focus:outline-none focus:ring-2 ${
              errors.name
                ? 'border-rose-400 focus:border-rose-500 focus:ring-rose-200'
                : 'border-slate-300 focus:border-teal-500 focus:ring-teal-200'
            }`}
          />
          {errors.name && <p className="mt-1 text-xs text-rose-600">{errors.name}</p>}
        </div>
        <div>
          <label htmlFor="rsvp-email" className="mb-1.5 block text-sm font-medium text-slate-700">
            Email <span className="text-rose-500">*</span>
          </label>
          <input
            id="rsvp-email"
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="jordan@example.com"
            className={`w-full rounded-lg border px-3 py-2 text-sm text-slate-900 placeholder:text-slate-400 transition-colors focus:outline-none focus:ring-2 ${
              errors.email
                ? 'border-rose-400 focus:border-rose-500 focus:ring-rose-200'
                : 'border-slate-300 focus:border-teal-500 focus:ring-teal-200'
            }`}
          />
          {errors.email && <p className="mt-1 text-xs text-rose-600">{errors.email}</p>}
        </div>
      </div>

      {submitError && (
        <div
          role="alert"
          className="mt-4 rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700"
        >
          {submitError}
        </div>
      )}

      <div className="mt-5 flex flex-col gap-3 sm:flex-row">
        <button
          type="button"
          onClick={() => handleSubmit('yes')}
          disabled={saving || isFull}
          className="inline-flex flex-1 items-center justify-center gap-2 rounded-lg bg-teal-600 px-5 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-teal-700 focus:outline-none focus:ring-2 focus:ring-teal-400 focus:ring-offset-2 disabled:cursor-not-allowed disabled:bg-slate-300 disabled:text-slate-500"
        >
          <CheckCircle2 className="h-4 w-4" aria-hidden />
          {saving ? 'Saving…' : 'Yes, count me in'}
        </button>
        <button
          type="button"
          onClick={() => handleSubmit('no')}
          disabled={saving}
          className="inline-flex flex-1 items-center justify-center gap-2 rounded-lg border border-slate-300 bg-white px-5 py-2.5 text-sm font-semibold text-slate-700 transition hover:bg-slate-50 focus:outline-none focus:ring-2 focus:ring-slate-300 focus:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-60"
        >
          <XCircle className="h-4 w-4" aria-hidden />
          {saving ? 'Saving…' : "No, I can't make it"}
        </button>
      </div>
      {isFull && (
        <p className="mt-3 text-xs text-slate-500">
          The "yes" button is disabled because the event has reached its capacity of {event.capacity}.
        </p>
      )}
    </div>
  );
}
