import { FormEvent, useState } from 'react';
import { CalendarDays, Save, X } from 'lucide-react';
import { Button, ErrorNote, Field, inputClass } from './ui';
import { EventRow } from '../lib/supabase';
import { toLocalInputValue } from '../lib/validation';

export interface EventFormValues {
  title: string;
  description: string;
  starts_at: string;
  location: string;
  capacity: number;
}

const empty: EventFormValues = { title: '', description: '', starts_at: '', location: '', capacity: 20 };

function fromEvent(e: EventRow): EventFormValues {
  return {
    title: e.title,
    description: e.description ?? '',
    starts_at: toLocalInputValue(new Date(e.starts_at)),
    location: e.location,
    capacity: e.capacity,
  };
}

export default function EventForm({
  initial,
  minCapacity = 1,
  submitError,
  saving,
  onSubmit,
  onCancel,
}: {
  initial?: EventRow;
  minCapacity?: number;
  submitError: string | null;
  saving: boolean;
  onSubmit: (values: EventFormValues) => void;
  onCancel: () => void;
}) {
  const [values, setValues] = useState<EventFormValues>(initial ? fromEvent(initial) : empty);
  const [errors, setErrors] = useState<Partial<Record<keyof EventFormValues, string>>>({});

  function set<K extends keyof EventFormValues>(key: K, value: EventFormValues[K]) {
    setValues((v) => ({ ...v, [key]: value }));
    setErrors((e) => ({ ...e, [key]: undefined }));
  }

  function handleSubmit(ev: FormEvent) {
    ev.preventDefault();
    const next: typeof errors = {};
    if (!values.title.trim()) next.title = 'Please give the event a title.';
    if (!values.starts_at) next.starts_at = 'Please pick a date and time.';
    else if (new Date(values.starts_at).toString() === 'Invalid Date')
      next.starts_at = 'That date and time is not valid.';
    if (!values.location.trim()) next.location = 'Please add a location.';
    if (!Number.isInteger(values.capacity) || values.capacity < 1)
      next.capacity = 'Capacity must be a whole number of at least 1.';
    else if (values.capacity < minCapacity)
      next.capacity = `Capacity cannot be less than current "yes" RSVPs (${minCapacity}).`;
    setErrors(next);
    if (Object.keys(next).some((k) => next[k as keyof typeof next])) return;
    onSubmit({
      ...values,
      title: values.title.trim(),
      location: values.location.trim(),
      description: values.description.trim() || null as unknown as string,
      starts_at: new Date(values.starts_at).toISOString(),
    });
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      {submitError && <ErrorNote message={submitError} />}
      <Field label="Title" error={errors.title}>
        <input
          className={inputClass}
          value={values.title}
          onChange={(e) => set('title', e.target.value)}
          placeholder="Summer garden party"
          maxLength={120}
        />
      </Field>
      <Field label="Description" hint="Optional — tell people what to expect.">
        <textarea
          className={inputClass}
          rows={3}
          value={values.description}
          onChange={(e) => set('description', e.target.value)}
          placeholder="Food, drinks, music in the backyard…"
        />
      </Field>
      <Field label="Date & time" error={errors.starts_at}>
        <div className="relative">
          <input
            type="datetime-local"
            className={`${inputClass} pr-10`}
            value={values.starts_at}
            onChange={(e) => set('starts_at', e.target.value)}
          />
          <CalendarDays size={16} className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-slate-400" />
        </div>
      </Field>
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <Field label="Location" error={errors.location}>
          <input
            className={inputClass}
            value={values.location}
            onChange={(e) => set('location', e.target.value)}
            placeholder="Community hall, Main St"
            maxLength={160}
          />
        </Field>
        <Field label="Capacity" error={errors.capacity} hint="Maximum number of yes RSVPs.">
          <input
            type="number"
            min={minCapacity}
            step={1}
            className={inputClass}
            value={Number.isNaN(values.capacity) || values.capacity === 0 ? '' : values.capacity}
            onChange={(e) => set('capacity', e.target.value === '' ? 0 : Number(e.target.value))}
          />
        </Field>
      </div>
      <div className="flex justify-end gap-2 pt-2">
        <Button type="button" variant="secondary" onClick={onCancel} disabled={saving}>
          <X size={16} /> Cancel
        </Button>
        <Button type="submit" disabled={saving}>
          <Save size={16} /> {saving ? 'Saving…' : 'Save event'}
        </Button>
      </div>
    </form>
  );
}
