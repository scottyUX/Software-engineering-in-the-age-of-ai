import { useEffect, useState } from 'react';
import { ArrowLeft, CalendarDays, CheckCircle2, Mail, MapPin, Pencil, Trash2, UserCheck, UserX, Users, XCircle } from 'lucide-react';
import { supabase, EventRow, RsvpRow } from '../lib/supabase';
import { EMAIL_RE, formatDateTime } from '../lib/validation';
import { Button, ErrorNote, Field, inputClass, Spinner } from '../components/ui';
import EventForm, { EventFormValues } from '../components/EventForm';

type Mode = 'view' | 'edit';

export default function EventDetail({ id, onBack }: { id: string; onBack: () => void }) {
  const [event, setEvent] = useState<EventRow | null>(null);
  const [rsvps, setRsvps] = useState<RsvpRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);

  const [mode, setMode] = useState<Mode>('view');
  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState<string | null>(null);
  const [deleting, setDeleting] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);

  // rsvp form
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [rsvpError, setRsvpError] = useState<string | null>(null);
  const [rsvpSuccess, setRsvpSuccess] = useState<string | null>(null);
  const [rsvpBusy, setRsvpBusy] = useState(false);

  async function load() {
    setLoadError(null);
    const [{ data: ev, error: evErr }, { data: rsv, error: rsvpErr }] = await Promise.all([
      supabase.from('events').select('*').eq('id', id).maybeSingle(),
      supabase.from('rsvps').select('*').eq('event_id', id).order('created_at', { ascending: true }),
    ]);
    if (evErr || rsvpErr || !ev) {
      setLoadError('We could not load this event. It may have been deleted.');
      setLoading(false);
      return;
    }
    setEvent(ev as EventRow);
    setRsvps((rsv ?? []) as RsvpRow[]);
    setLoading(false);
  }

  useEffect(() => {
    setLoading(true);
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  if (loading) return <Spinner label="Loading event…" />;
  if (loadError || !event)
    return (
      <div className="space-y-4">
        <Button variant="ghost" onClick={onBack}>
          <ArrowLeft size={16} /> All events
        </Button>
        {loadError && <ErrorNote message={loadError} />}
      </div>
    );

  const yesCount = rsvps.filter((r) => r.status === 'yes').length;
  const noCount = rsvps.length - yesCount;
  const isFull = yesCount >= event.capacity;

  async function saveEvent(values: EventFormValues) {
    setSaving(true);
    setSaveError(null);
    const { error: err } = await supabase
      .from('events')
      .update({
        title: values.title,
        description: values.description,
        starts_at: values.starts_at,
        location: values.location,
        capacity: values.capacity,
      })
      .eq('id', id);
    setSaving(false);
    if (err) {
      setSaveError('We could not save the event. Please try again.');
      return;
    }
    setMode('view');
    await load();
  }

  async function deleteEvent() {
    setDeleting(true);
    const { error: err } = await supabase.from('events').delete().eq('id', id);
    if (err) {
      setDeleting(false);
      setConfirmDelete(false);
      setSaveError('We could not delete the event. Please try again.');
      return;
    }
    onBack();
  }

  async function submitRsvp(status: 'yes' | 'no') {
    setRsvpError(null);
    setRsvpSuccess(null);
    if (!name.trim() || !email.trim()) {
      setRsvpError('Please enter your name and email.');
      return;
    }
    if (!EMAIL_RE.test(email.trim())) {
      setRsvpError('Please enter a valid email address, like name@example.com.');
      return;
    }
    setRsvpBusy(true);
    const { error: err } = await supabase.from('rsvps').upsert(
      { event_id: id, name: name.trim(), email: email.trim().toLowerCase(), status },
      { onConflict: 'event_id,email' }
    );
    setRsvpBusy(false);
    if (err) {
      if (err.message.includes('Event full')) {
        setRsvpError('Event full — this event has reached its capacity.');
      } else {
        setRsvpError('We could not save your RSVP. Please try again.');
      }
      return;
    }
    setRsvpSuccess(
      status === 'yes'
        ? "You're on the list! See you there."
        : "Got it — you've declined the invitation."
    );
    await load();
  }

  return (
    <div className="space-y-6">
      <Button variant="ghost" onClick={onBack} className="-ml-2">
        <ArrowLeft size={16} /> All events
      </Button>

      {mode === 'edit' ? (
        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <h2 className="mb-4 text-lg font-semibold text-slate-900">Edit event</h2>
          <EventForm
            initial={event}
            minCapacity={Math.max(1, yesCount)}
            saving={saving}
            submitError={saveError}
            onSubmit={saveEvent}
            onCancel={() => setMode('view')}
          />
        </section>
      ) : (
        <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
          <div className="border-b border-slate-100 bg-gradient-to-r from-teal-600 to-emerald-600 px-6 py-6 text-white sm:px-8">
            <p className="text-sm font-medium text-teal-100">{formatDateTime(event.starts_at)}</p>
            <h1 className="mt-1 text-2xl font-bold tracking-tight">{event.title}</h1>
          </div>
          <div className="space-y-5 px-6 py-6 sm:px-8">
            <div className="flex flex-wrap items-center gap-x-6 gap-y-2 text-sm text-slate-600">
              <span className="inline-flex items-center gap-1.5">
                <MapPin size={15} className="text-slate-400" /> {event.location}
              </span>
              <span className="inline-flex items-center gap-1.5">
                <CalendarDays size={15} className="text-slate-400" /> {formatDateTime(event.starts_at)}
              </span>
              <span
                className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-semibold ${
                  isFull ? 'bg-rose-50 text-rose-700' : 'bg-emerald-50 text-emerald-700'
                }`}
              >
                <Users size={13} />
                {isFull ? 'Event full' : `${yesCount} of ${event.capacity} spots taken`}
              </span>
            </div>

            {event.description && <p className="text-sm leading-relaxed text-slate-700">{event.description}</p>}

            <div className="flex flex-wrap items-center gap-2 border-t border-slate-100 pt-4">
              <Button variant="secondary" onClick={() => { setSaveError(null); setMode('edit'); }}>
                <Pencil size={15} /> Edit
              </Button>
              {confirmDelete ? (
                <span className="inline-flex items-center gap-2 text-sm text-slate-600">
                  Delete this event and all its RSVPs?
                  <Button variant="danger" onClick={deleteEvent} disabled={deleting}>
                    <Trash2 size={15} /> {deleting ? 'Deleting…' : 'Yes, delete'}
                  </Button>
                  <Button variant="ghost" onClick={() => setConfirmDelete(false)}>
                    Keep it
                  </Button>
                </span>
              ) : (
                <Button variant="ghost" onClick={() => setConfirmDelete(true)}>
                  <Trash2 size={15} /> Delete
                </Button>
              )}
            </div>
            {saveError && mode === 'view' && <ErrorNote message={saveError} />}
          </div>
        </section>
      )}

      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
        <h2 className="text-lg font-semibold text-slate-900">RSVP to this event</h2>
        <p className="mt-1 text-sm text-slate-500">
          {isFull
            ? 'This event is at capacity, but you can still let us know you cannot make it.'
            : 'Will you be joining us?'}
        </p>

        {isFull && (
          <div className="mt-4 rounded-lg border border-amber-200 bg-amber-50 px-4 py-3 text-sm font-medium text-amber-800">
            Event full — no more yes RSVPs can be accepted.
          </div>
        )}

        <div className="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-2">
          <Field label="Your name">
            <input
              className={inputClass}
              value={name}
              onChange={(e) => { setName(e.target.value); setRsvpError(null); setRsvpSuccess(null); }}
              placeholder="Alex Johnson"
              maxLength={100}
            />
          </Field>
          <Field label="Your email">
            <input
              type="email"
              className={inputClass}
              value={email}
              onChange={(e) => { setEmail(e.target.value); setRsvpError(null); setRsvpSuccess(null); }}
              placeholder="alex@example.com"
            />
          </Field>
        </div>

        <div className="mt-4 flex flex-wrap gap-2">
          <Button onClick={() => submitRsvp('yes')} disabled={rsvpBusy} className="bg-emerald-600 hover:bg-emerald-700 disabled:bg-emerald-600/50">
            {rsvpBusy ? <UserCheck size={16} /> : <CheckCircle2 size={16} />} Yes, I'll be there
          </Button>
          <Button variant="secondary" onClick={() => submitRsvp('no')} disabled={rsvpBusy}>
            {rsvpBusy ? <UserX size={16} /> : <XCircle size={16} />} No, I can't make it
          </Button>
        </div>

        {rsvpError && <div className="mt-3"><ErrorNote message={rsvpError} /></div>}
        {rsvpSuccess && (
          <div className="mt-3 flex items-center gap-2 rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-2.5 text-sm text-emerald-700">
            <CheckCircle2 size={16} /> {rsvpSuccess}
          </div>
        )}
        <p className="mt-3 text-xs text-slate-400">
          <Mail size={11} className="mr-1 inline" />
          One RSVP per email — submitting again updates your previous answer.
        </p>
      </section>

      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
        <h2 className="text-lg font-semibold text-slate-900">
          Who's coming{' '}
          <span className={`ml-1 text-sm font-medium ${isFull ? 'text-rose-600' : 'text-emerald-600'}`}>
            {yesCount} / {event.capacity} yes
          </span>
        </h2>
        <div className="mt-3 h-2.5 w-full overflow-hidden rounded-full bg-slate-100">
          <div
            className={`h-full rounded-full transition-all duration-500 ${isFull ? 'bg-rose-500' : 'bg-emerald-500'}`}
            style={{ width: `${Math.min(100, (yesCount / event.capacity) * 100)}%` }}
          />
        </div>
        {rsvps.length === 0 ? (
          <p className="mt-4 text-sm text-slate-500">No RSVPs yet.</p>
        ) : (
          <ul className="mt-4 divide-y divide-slate-100">
            {rsvps.map((r) => (
              <li key={r.id} className="flex items-center justify-between py-2.5 text-sm">
                <span className="font-medium text-slate-800">{r.name}</span>
                <span
                  className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-medium ${
                    r.status === 'yes' ? 'bg-emerald-50 text-emerald-700' : 'bg-slate-100 text-slate-500'
                  }`}
                >
                  {r.status === 'yes' ? <CheckCircle2 size={12} /> : <XCircle size={12} />}
                  {r.status === 'yes' ? 'Going' : 'Not going'}
                </span>
              </li>
            ))}
          </ul>
        )}
        <p className="mt-2 text-xs text-slate-400">{noCount} decline{noCount === 1 ? '' : 's'} so far</p>
      </section>
    </div>
  );
}
