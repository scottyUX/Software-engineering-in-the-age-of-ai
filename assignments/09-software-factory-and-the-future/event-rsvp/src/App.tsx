import { useState } from 'react';
import { CalendarDays } from 'lucide-react';
import EventList from '@/pages/EventList';
import EventDetail from '@/pages/EventDetail';

export default function App() {
  const [selectedEventId, setSelectedEventId] = useState<string | null>(null);

  return (
    <div className="min-h-screen bg-stone-50 text-stone-900 antialiased">
      <header className="sticky top-0 z-40 border-b border-stone-200/80 bg-white/85 backdrop-blur">
        <div className="mx-auto max-w-5xl px-4 sm:px-6">
          <div className="flex h-16 items-center justify-between">
            <button
              onClick={() => setSelectedEventId(null)}
              className="inline-flex items-center gap-2.5 rounded-lg px-2 py-1.5 -ml-2 hover:bg-stone-100 transition-colors"
            >
              <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-emerald-600 text-white">
                <CalendarDays className="h-4.5 w-4.5" />
              </span>
              <span className="text-base font-semibold tracking-tight">Gatherly</span>
            </button>
            <span className="text-xs font-medium text-stone-400">Event RSVPs made simple</span>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-5xl px-4 sm:px-6 py-8">
        {selectedEventId ? (
          <EventDetail
            eventId={selectedEventId}
            onBack={() => setSelectedEventId(null)}
            onEventDeleted={() => setSelectedEventId(null)}
          />
        ) : (
          <EventList onOpenEvent={setSelectedEventId} />
        )}
      </main>

      <footer className="mx-auto max-w-5xl px-4 sm:px-6 pb-10 text-center text-xs text-stone-400">
        Gatherly — collect RSVPs with capacity limits and live counts.
      </footer>
    </div>
  );
}
