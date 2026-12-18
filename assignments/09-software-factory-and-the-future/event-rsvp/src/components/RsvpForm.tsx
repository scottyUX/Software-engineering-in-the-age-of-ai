import { useState } from 'react';
import { CheckCircle, CircleX } from 'lucide-react';
import type { RsvpStatus } from '@/lib/types';
import { isValidEmail } from '@/lib/utils';

interface RsvpFormProps {
  eventId: string;
  onSubmit: (
    eventId: string,
    name: string,
    email: string,
    status: RsvpStatus
  ) => Promise<string | null>;
  onSuccess: (status: RsvpStatus) => void;
}

export default function RsvpForm({ eventId, onSubmit, onSuccess }: RsvpFormProps) {
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [status, setStatus] = useState<RsvpStatus>('yes');
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setFormError(null);
    const next: Record<string, string> = {};
    if (!name.trim()) next.name = 'Please enter your name.';
    if (!email.trim()) {
      next.email = 'Please enter your email address.';
    } else if (!isValidEmail(email)) {
      next.email = 'That email address does not look right — please check it.';
    }
    setErrors(next);
    if (Object.keys(next).length > 0) return;

    setSubmitting(true);
    const error = await onSubmit(eventId, name.trim(), email.trim().toLowerCase(), status);
    setSubmitting(false);
    if (error) {
      setFormError(error);
      return;
    }
    setName('');
    setEmail('');
    setStatus('yes');
    onSuccess(status);
  }

  const inputClass =
    'w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 placeholder-slate-400 focus:border-amber-500 focus:outline-none focus:ring-2 focus:ring-amber-500/30';

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      {formError && (
        <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {formError}
        </div>
      )}

      <div className="grid gap-4 sm:grid-cols-2">
        <div>
          <label htmlFor="rsvp-name" className="mb-1 block text-sm font-medium text-slate-700">
            Your name <span className="text-red-500">*</span>
          </label>
          <input
            id="rsvp-name"
            className={inputClass}
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Jane Doe"
          />
          {errors.name && <p className="mt-1 text-xs text-red-600">{errors.name}</p>}
        </div>

        <div>
          <label htmlFor="rsvp-email" className="mb-1 block text-sm font-medium text-slate-700">
            Your email <span className="text-red-500">*</span>
          </label>
          <input
            id="rsvp-email"
            type="email"
            className={inputClass}
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="jane@example.com"
          />
          {errors.email && <p className="mt-1 text-xs text-red-600">{errors.email}</p>}
        </div>
      </div>

      <div>
        <span className="mb-1 block text-sm font-medium text-slate-700">
          Will you attend? <span className="text-red-500">*</span>
        </span>
        <div className="flex gap-2">
          <button
            type="button"
            onClick={() => setStatus('yes')}
            className={`flex flex-1 items-center justify-center gap-2 rounded-lg border px-4 py-2.5 text-sm font-semibold transition ${
              status === 'yes'
                ? 'border-emerald-600 bg-emerald-600 text-white'
                : 'border-slate-300 bg-white text-slate-700 hover:bg-slate-50'
            }`}
          >
            <CheckCircle className="h-4 w-4" />
            Yes, I'll be there
          </button>
          <button
            type="button"
            onClick={() => setStatus('no')}
            className={`flex flex-1 items-center justify-center gap-2 rounded-lg border px-4 py-2.5 text-sm font-semibold transition ${
              status === 'no'
                ? 'border-slate-700 bg-slate-700 text-white'
                : 'border-slate-300 bg-white text-slate-700 hover:bg-slate-50'
            }`}
          >
            <CircleX className="h-4 w-4" />
            No, can't make it
          </button>
        </div>
      </div>

      <button
        type="submit"
        disabled={submitting}
        className="w-full rounded-lg bg-amber-600 px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-amber-700 disabled:cursor-not-allowed disabled:opacity-60 sm:w-auto"
      >
        {submitting ? 'Sending…' : 'Send RSVP'}
      </button>
    </form>
  );
}
