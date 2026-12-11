import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { api } from '@/lib/api';
import EventForm from '@/components/EventForm';

export default function CreateEventPage() {
  const navigate = useNavigate();
  const [busy, setBusy] = useState(false);

  return (
    <div className="mx-auto max-w-2xl">
      <h1 className="font-display text-3xl font-bold tracking-tight text-stone-900">
        Create event
      </h1>
      <p className="mt-1 text-stone-600">Set up an event and start collecting RSVPs.</p>

      <div className="card mt-8 p-6 sm:p-8">
        <EventForm
          submitLabel={busy ? 'Creating…' : 'Create event'}
          onSubmit={async (input) => {
            setBusy(true);
            const res = await api.createEvent(input);
            navigate(`/events/${res.event.id}`);
          }}
        />
      </div>
    </div>
  );
}
