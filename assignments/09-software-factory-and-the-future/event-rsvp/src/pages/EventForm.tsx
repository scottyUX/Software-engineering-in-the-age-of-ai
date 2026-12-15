import { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { ArrowLeft, Loader2 } from 'lucide-react';
import { supabase } from '@/lib/supabase';
import { ErrorNote, FieldError, Spinner } from '@/components/ui';
import { validateEventForm } from '@/lib/eventValidation';
import { CAPACITY_BELOW_ATTENDEES_CODE } from '@/lib/rsvp';

function toDatetimeLocal(iso: string) {
  const d = new Date(iso);
  const pad = (n: number) => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(
    d.getHours()
  )}:${pad(d.getMinutes())}`;
}

export default function EventForm() {
  const { id } = useParams<{ id: string }>();
  const isEdit = Boolean(id);
  const navigate = useNavigate();

  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [startsAt, setStartsAt] = useState('');
  const [location, setLocation] = useState('');
  const [capacity, setCapacity] = useState('');
  const [yesCount, setYesCount] = useState(0);

  const [loading, setLoading] = useState(isEdit);
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});

  useEffect(() => {
    if (!isEdit) return;
    let cancelled = false;

    (async () => {
      const { data, error } = await supabase
        .from('events')
        .select('*, rsvps(status)')
        .eq('id', id)
        .maybeSingle();

      if (cancelled) return;
      if (error || !data) {
        setFormError('Could not load this event to edit.');
        setLoading(false);
        return;
      }
      const ev = data as {
        title: string;
        description: string | null;
        starts_at: string;
        location: string;
        capacity: number;
        rsvps: { status: string }[];
      };
      setTitle(ev.title);
      setDescription(ev.description ?? '');
      setStartsAt(toDatetimeLocal(ev.starts_at));
      setLocation(ev.location);
      setCapacity(String(ev.capacity));
      setYesCount(ev.rsvps.filter((r) => r.status === 'yes').length);
      setLoading(false);
    })();

    return () => {
      cancelled = true;
    };
  }, [id, isEdit]);

  function validate(): boolean {
    const errors = validateEventForm({ title, startsAt, location, capacity }, yesCount);
    setFieldErrors(errors);
    return Object.keys(errors).length === 0;
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setFormError(null);
    if (!validate()) return;

    setSaving(true);
    const payload = {
      title: title.trim(),
      description: description.trim() || null,
      starts_at: new Date(startsAt).toISOString(),
      location: location.trim(),
      capacity: Number(capacity),
    };

    const { error: err } = isEdit
      ? await supabase.from('events').update(payload).eq('id', id)
      : await supabase.from('events').insert(payload);

    setSaving(false);
    if (err) {
      if (err.message?.includes(CAPACITY_BELOW_ATTENDEES_CODE)) {
        setFieldErrors({
          capacity: "Capacity can't be lower than the number of people already going.",
        });
        return;
      }
      setFormError(
        isEdit
          ? 'Could not save your changes. Please try again.'
          : 'Could not create the event. Please try again.'
      );
      return;
    }
    navigate(isEdit ? `/events/${id}` : '/');
  }

  if (loading) return <Spinner label="Loading event…" />;

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <Link
        to={isEdit && id ? `/events/${id}` : '/'}
        className="inline-flex items-center gap-1.5 text-sm font-medium text-neutral-600 hover:text-neutral-900 transition-colors"
      >
        <ArrowLeft className="w-4 h-4" />
        {isEdit ? 'Back to event' : 'Back to all events'}
      </Link>

      <div className="rounded-xl border border-neutral-200 bg-white p-6">
        <h1 className="text-2xl font-semibold tracking-tight text-neutral-900">
          {isEdit ? 'Edit event' : 'Create an event'}
        </h1>

        {formError && <div className="mt-4"><ErrorNote message={formError} /></div>}

        <form onSubmit={handleSubmit} className="mt-6 space-y-5" noValidate>
          <div>
            <label htmlFor="ev-title" className="block text-sm font-medium text-neutral-700">
              Title
            </label>
            <input
              id="ev-title"
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Team meet-up"
              className="mt-1 block w-full rounded-lg border border-neutral-300 px-3 py-2 text-sm focus:border-teal-500 focus:ring-2 focus:ring-teal-100 outline-none transition-colors"
            />
            {fieldErrors.title && <FieldError message={fieldErrors.title} />}
          </div>

          <div>
            <label htmlFor="ev-desc" className="block text-sm font-medium text-neutral-700">
              Description <span className="font-normal text-neutral-400">(optional)</span>
            </label>
            <textarea
              id="ev-desc"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              rows={3}
              placeholder="What's this event about?"
              className="mt-1 block w-full rounded-lg border border-neutral-300 px-3 py-2 text-sm focus:border-teal-500 focus:ring-2 focus:ring-teal-100 outline-none transition-colors"
            />
          </div>

          <div className="grid gap-5 sm:grid-cols-2">
            <div>
              <label htmlFor="ev-when" className="block text-sm font-medium text-neutral-700">
                Date &amp; time
              </label>
              <input
                id="ev-when"
                type="datetime-local"
                value={startsAt}
                onChange={(e) => setStartsAt(e.target.value)}
                className="mt-1 block w-full rounded-lg border border-neutral-300 px-3 py-2 text-sm focus:border-teal-500 focus:ring-2 focus:ring-teal-100 outline-none transition-colors"
              />
              {fieldErrors.startsAt && <FieldError message={fieldErrors.startsAt} />}
            </div>

            <div>
              <label htmlFor="ev-capacity" className="block text-sm font-medium text-neutral-700">
                Capacity
              </label>
              <input
                id="ev-capacity"
                type="number"
                min={1}
                value={capacity}
                onChange={(e) => setCapacity(e.target.value)}
                placeholder="50"
                className="mt-1 block w-full rounded-lg border border-neutral-300 px-3 py-2 text-sm focus:border-teal-500 focus:ring-2 focus:ring-teal-100 outline-none transition-colors"
              />
              {fieldErrors.capacity && <FieldError message={fieldErrors.capacity} />}
            </div>
          </div>

          <div>
            <label htmlFor="ev-location" className="block text-sm font-medium text-neutral-700">
              Location
            </label>
            <input
              id="ev-location"
              type="text"
              value={location}
              onChange={(e) => setLocation(e.target.value)}
              placeholder="Community Hall, Main Street"
              className="mt-1 block w-full rounded-lg border border-neutral-300 px-3 py-2 text-sm focus:border-teal-500 focus:ring-2 focus:ring-teal-100 outline-none transition-colors"
            />
            {fieldErrors.location && <FieldError message={fieldErrors.location} />}
          </div>

          <button
            type="submit"
            disabled={saving}
            className="inline-flex items-center justify-center gap-2 w-full sm:w-auto rounded-lg bg-teal-600 px-5 py-2.5 text-sm font-medium text-white hover:bg-teal-700 transition-colors disabled:opacity-50"
          >
            {saving && <Loader2 className="w-4 h-4 animate-spin" />}
            {isEdit ? 'Save changes' : 'Create event'}
          </button>
        </form>
      </div>
    </div>
  );
}
