import { FormEvent, useState } from 'react';
import { ApiError, EventInput } from '@/lib/api';

interface EventFormProps {
  initial?: Partial<EventInput>;
  submitLabel: string;
  onSubmit: (input: EventInput) => Promise<void>;
}

export default function EventForm({ initial, submitLabel, onSubmit }: EventFormProps) {
  const [title, setTitle] = useState(initial?.title ?? '');
  const [description, setDescription] = useState(initial?.description ?? '');
  const [dateTime, setDateTime] = useState(initial?.dateTime ?? '');
  const [location, setLocation] = useState(initial?.location ?? '');
  const [capacity, setCapacity] = useState(
    initial?.capacity !== undefined ? String(initial.capacity) : ''
  );
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [formError, setFormError] = useState('');
  const [busy, setBusy] = useState(false);

  const validateLocal = (): Record<string, string> => {
    const errors: Record<string, string> = {};
    if (!title.trim()) errors.title = 'Title is required.';
    if (!dateTime) errors.dateTime = 'Date and time are required.';
    if (!location.trim()) errors.location = 'Location is required.';
    const cap = Number(capacity);
    if (capacity === '') errors.capacity = 'Capacity is required.';
    else if (!Number.isInteger(cap) || cap < 1)
      errors.capacity = 'Capacity must be a whole number of at least 1.';
    return errors;
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setFormError('');
    const errors = validateLocal();
    setFieldErrors(errors);
    if (Object.keys(errors).length) return;

    setBusy(true);
    try {
      await onSubmit({
        title: title.trim(),
        description: description.trim(),
        dateTime,
        location: location.trim(),
        capacity,
      });
    } catch (err) {
      if (err instanceof ApiError) {
        setFieldErrors(err.fieldErrors);
        setFormError(Object.keys(err.fieldErrors).length ? '' : err.message);
      } else {
        setFormError('Something went wrong. Please try again.');
      }
      setBusy(false);
    }
  };

  const field = (key: keyof typeof fieldErrors) =>
    fieldErrors[key] ? 'input input-error' : 'input';

  return (
    <form onSubmit={handleSubmit} noValidate className="space-y-5">
      {formError && (
        <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {formError}
        </div>
      )}

      <div>
        <label htmlFor="title" className="label">
          Title <span className="text-red-500">*</span>
        </label>
        <input
          id="title"
          type="text"
          className={field('title')}
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          placeholder="e.g. Summer Community Meetup"
          maxLength={120}
        />
        {fieldErrors.title && <p className="field-error">{fieldErrors.title}</p>}
      </div>

      <div>
        <label htmlFor="description" className="label">
          Description
        </label>
        <textarea
          id="description"
          className={`${field('description')} min-h-[100px] resize-y`}
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          placeholder="What is this event about?"
          maxLength={2000}
        />
        {fieldErrors.description && <p className="field-error">{fieldErrors.description}</p>}
      </div>

      <div className="grid gap-5 sm:grid-cols-2">
        <div>
          <label htmlFor="dateTime" className="label">
            Date &amp; time <span className="text-red-500">*</span>
          </label>
          <input
            id="dateTime"
            type="datetime-local"
            className={field('dateTime')}
            value={dateTime}
            onChange={(e) => setDateTime(e.target.value)}
          />
          {fieldErrors.dateTime && <p className="field-error">{fieldErrors.dateTime}</p>}
        </div>

        <div>
          <label htmlFor="capacity" className="label">
            Capacity <span className="text-red-500">*</span>
          </label>
          <input
            id="capacity"
            type="number"
            min={1}
            step={1}
            className={field('capacity')}
            value={capacity}
            onChange={(e) => setCapacity(e.target.value)}
            placeholder="e.g. 50"
          />
          {fieldErrors.capacity && <p className="field-error">{fieldErrors.capacity}</p>}
        </div>
      </div>

      <div>
        <label htmlFor="location" className="label">
          Location <span className="text-red-500">*</span>
        </label>
        <input
          id="location"
          type="text"
          className={field('location')}
          value={location}
          onChange={(e) => setLocation(e.target.value)}
          placeholder="e.g. Riverside Park Pavilion"
          maxLength={200}
        />
        {fieldErrors.location && <p className="field-error">{fieldErrors.location}</p>}
      </div>

      <div className="flex justify-end gap-3 pt-2">
        <a href="/events" className="btn-secondary">
          Cancel
        </a>
        <button type="submit" className="btn-primary" disabled={busy}>
          {busy ? 'Saving…' : submitLabel}
        </button>
      </div>
    </form>
  );
}
