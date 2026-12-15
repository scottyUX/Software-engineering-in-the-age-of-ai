import { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { ArrowLeft } from 'lucide-react';
import EventForm from '@/components/EventForm';
import { fetchEvent, updateEvent } from '@/lib/data';
import type { Event } from '@/types';

export default function EventEditPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [event, setEvent] = useState<Event | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    if (!id) return;
    fetchEvent(id)
      .then((result) => {
        if (!result) {
          setError('This event could not be found.');
          return;
        }
        setEvent(result.event);
      })
      .catch((err) => setError(err?.message ?? 'Could not load this event.'))
      .finally(() => setLoading(false));
  }, [id]);

  if (loading) {
    return <div className="h-96 animate-pulse rounded-xl bg-white shadow-sm" />;
  }

  if (!event) {
    return (
      <div className="rounded-xl border border-rose-200 bg-rose-50 px-5 py-4 text-sm text-rose-700">
        {error || 'This event could not be found.'}
        <Link to="/" className="ml-2 font-medium underline">Back to events</Link>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <Link to={`/events/${event.id}`} className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-500 transition hover:text-slate-800">
        <ArrowLeft className="h-4 w-4" />
        Back to event
      </Link>
      <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
        <h1 className="text-2xl font-bold text-slate-900">Edit event</h1>
        <p className="mt-1 text-sm text-slate-500">Update the details below. Existing RSVPs are kept.</p>
        <div className="mt-6">
          <EventForm
            initial={event}
            submitLabel="Save changes"
            onSubmit={async (input) => {
              await updateEvent(event.id, input);
              navigate(`/events/${event.id}`);
            }}
          />
        </div>
      </div>
    </div>
  );
}