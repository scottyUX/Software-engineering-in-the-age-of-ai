import { useMemo, useState } from 'react';
import { User, Mail, CheckCircle2 } from 'lucide-react';
import { submitRsvp, AppError } from '@/lib/data';
import { isValidEmail } from '@/lib/format';
import type { Rsvp } from '@/types';

interface Props {
  eventId: string;
  existingRsvps: Rsvp[];
  isFull: boolean;
  onDone: () => Promise<void> | void;
}

export default function RsvpForm({ eventId, existingRsvps, isFull, onDone }: Props) {
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [status, setStatus] = useState<'yes' | 'no'>('yes');
  const [errors, setErrors] = useState<{ name?: string; email?: string }>({});
  const [serverError, setServerError] = useState('');
  const [success, setSuccess] = useState('');
  const [saving, setSaving] = useState(false);

  const existing = useMemo(() => {
    const normalized = email.trim().toLowerCase();
    if (!normalized) return null;
    return existingRsvps.find((r) => r.attendee_email.toLowerCase() === normalized) ?? null;
  }, [email, existingRsvps]);

  const yesBlocked = isFull && status === 'yes' && existing?.status !== 'yes';

  function clearFeedback() {
    setSuccess('');
    setServerError('');
  }

  function validate(): boolean {
    const next: { name?: string; email?: string } = {};
    if (!name.trim()) next.name = 'Please tell us your name.';
    if (!email.trim()) next.email = 'Please enter your email so we can confirm your RSVP.';
    else if (!isValidEmail(email)) next.email = 'That email address does not look valid.';
    setErrors(next);
    return Object.keys(next).length === 0;
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setServerError('');
    setSuccess('');
    if (yesBlocked) {
      setServerError('Event full - capacity has been reached.');
      return;
    }
    if (!validate()) return;
    setSaving(true);
    try {
      await submitRsvp(eventId, existing?.id ?? null, {
        attendee_name: name.trim(),
        attendee_email: email.trim(),
        status,
      });
      setSuccess(
        status === 'yes'
          ? 'You are on the list. See you there!'
          : 'Your response was saved. Sorry you can not make it.'
      );
      await onDone();
    } catch (err) {
      setServerError(err instanceof AppError ? err.friendly : 'Something went wrong. Please try again.');
    } finally {
      setSaving(false);
    }
  }

  const inputCls = (hasError: boolean) =>
    `w-full rounded-lg border bg-white px-3 py-2.5 pl-10 text-sm text-slate-900 placeholder:text-slate-400 outline-none transition focus:ring-2 ${
      hasError
        ? 'border-rose-300 focus:border-rose-400 focus:ring-rose-100'
        : 'border-slate-300 focus:border-teal-500 focus:ring-teal-100'
    }`;

  return (
    <form onSubmit={handleSubmit} noValidate className="mt-5 space-y-4">
      <div>
        <label htmlFor="rsvp-name" className="mb-1.5 block text-sm font-medium text-slate-700">Your name</label>
        <div className="relative">
          <User className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <input id="rsvp-name" value={name} disabled={saving} onChange={(e) => { setName(e.target.value); clearFeedback(); }} placeholder="Jane Doe" className={inputCls(!!errors.name)} />
        </div>
        {errors.name && <p className="mt-1.5 text-xs text-rose-600">{errors.name}</p>}
      </div>

      <div>
        <label htmlFor="rsvp-email" className="mb-1.5 block text-sm font-medium text-slate-700">Email</label>
        <div className="relative">
          <Mail className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <input id="rsvp-email" type="email" value={email} disabled={saving} onChange={(e) => { setEmail(e.target.value); clearFeedback(); }} placeholder="jane@example.com" className={inputCls(!!errors.email)} />
        </div>
        {errors.email && <p className="mt-1.5 text-xs text-rose-600">{errors.email}</p>}
        {existing && (
          <p className="mt-1.5 text-xs text-teal-700">You already responded - submitting again updates your answer.</p>
        )}
      </div>

      <fieldset>
        <legend className="mb-1.5 block text-sm font-medium text-slate-700">Will you attend?</legend>
        <div className="grid grid-cols-2 gap-3">
          <button
            type="button"
            disabled={saving} onClick={() => { setStatus('yes'); clearFeedback(); }}
            aria-pressed={status === 'yes'}
            className={`rounded-lg border px-4 py-2.5 text-sm font-semibold transition ${
              status === 'yes'
                ? 'border-teal-600 bg-teal-600 text-white shadow-sm'
                : 'border-slate-300 bg-white text-slate-600 hover:border-teal-400'
            }`}
          >
            Yes, I will be there
          </button>
          <button
            type="button"
            disabled={saving} onClick={() => { setStatus('no'); clearFeedback(); }}
            aria-pressed={status === 'no'}
            className={`rounded-lg border px-4 py-2.5 text-sm font-semibold transition ${
              status === 'no'
                ? 'border-slate-700 bg-slate-700 text-white shadow-sm'
                : 'border-slate-300 bg-white text-slate-600 hover:border-slate-500'
            }`}
          >
            No, I can not make it
          </button>
        </div>
      </fieldset>

      {yesBlocked && (
        <div className="rounded-lg border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-800">Event full - capacity has been reached.</div>
      )}
      {serverError && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">{serverError}</div>
      )}
      {success && (
        <div className="inline-flex items-center gap-1.5 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-700">
          <CheckCircle2 className="h-4 w-4" />
          {success}
        </div>
      )}

      <button
        type="submit"
        disabled={saving || yesBlocked}
        className="w-full rounded-lg bg-teal-600 px-5 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-teal-700 focus:outline-none focus:ring-2 focus:ring-teal-500 focus:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-60"
      >
        {saving ? 'Saving...' : existing ? 'Update my RSVP' : 'Send RSVP'}
      </button>
    </form>
  );
}