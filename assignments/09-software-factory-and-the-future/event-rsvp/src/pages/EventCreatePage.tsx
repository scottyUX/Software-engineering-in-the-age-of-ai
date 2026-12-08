import { Link, useNavigate } from 'react-router-dom';
import { ArrowLeft } from 'lucide-react';
import EventForm from '@/components/EventForm';
import { createEvent } from '@/lib/data';

export default function EventCreatePage() {
  const navigate = useNavigate();

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <Link to="/" className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-500 transition hover:text-slate-800">
        <ArrowLeft className="h-4 w-4" />
        All events
      </Link>
      <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
        <h1 className="text-2xl font-bold text-slate-900">Create an event</h1>
        <p className="mt-1 text-sm text-slate-500">Fill in the details below. Guests will be able to RSVP right away.</p>
        <div className="mt-6">
          <EventForm
            submitLabel="Create event"
            onSubmit={async (input) => {
              const event = await createEvent(input);
              navigate(`/events/${event.id}`);
            }}
          />
        </div>
      </div>
    </div>
  );
}