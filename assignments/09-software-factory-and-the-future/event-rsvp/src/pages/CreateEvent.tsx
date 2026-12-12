import { useState } from 'react';
import { ArrowLeft, PartyPopper } from 'lucide-react';
import { supabase } from '../lib/supabase';
import { Button } from '../components/ui';
import EventForm, { EventFormValues } from '../components/EventForm';

export default function CreateEvent({ onBack, onCreated }: { onBack: () => void; onCreated: (id: string) => void }) {
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(values: EventFormValues) {
    setSaving(true);
    setError(null);
    const { data, error: err } = await supabase
      .from('events')
      .insert({
        title: values.title,
        description: values.description,
        starts_at: values.starts_at,
        location: values.location,
        capacity: values.capacity,
      })
      .select('id')
      .single();
    setSaving(false);
    if (err || !data) {
      setError('We could not create the event. Please try again.');
      return;
    }
    onCreated((data as { id: string }).id);
  }

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <Button variant="ghost" onClick={onBack} className="-ml-2">
        <ArrowLeft size={16} /> All events
      </Button>
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
        <div className="mb-6 flex items-center gap-3">
          <span className="flex h-10 w-10 items-center justify-center rounded-full bg-teal-50 text-teal-600">
            <PartyPopper size={20} />
          </span>
          <div>
            <h1 className="text-xl font-bold text-slate-900">Create an event</h1>
            <p className="text-sm text-slate-500">People will be able to RSVP from its page.</p>
          </div>
        </div>
        <EventForm
          saving={saving}
          submitError={error}
          onSubmit={handleSubmit}
          onCancel={onBack}
        />
      </section>
    </div>
  );
}
