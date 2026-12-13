import { Routes, Route } from 'react-router-dom';
import EventsList from '@/pages/EventsList';
import EventDetail from '@/pages/EventDetail';
import EventForm from '@/pages/EventForm';

function App() {
  return (
    <div className="min-h-screen bg-neutral-50 text-neutral-900 font-sans">
      <header className="bg-white border-b border-neutral-200">
        <div className="max-w-5xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between">
          <a
            href="/"
            className="flex items-center gap-2 font-semibold text-lg tracking-tight text-neutral-900"
          >
            <span className="w-8 h-8 rounded-lg bg-teal-600 text-white flex items-center justify-center">
              <CalendarCheck className="w-5 h-5" />
            </span>
            Event RSVP
          </a>
          <a
            href="/events/new"
            className="inline-flex items-center gap-2 rounded-lg bg-teal-600 px-4 py-2 text-sm font-medium text-white hover:bg-teal-700 transition-colors"
          >
            <Plus className="w-4 h-4" />
            Create event
          </a>
        </div>
      </header>

      <main className="max-w-5xl mx-auto px-4 sm:px-6 py-8">
        <Routes>
          <Route path="/" element={<EventsList />} />
          <Route path="/events/new" element={<EventForm />} />
          <Route path="/events/:id" element={<EventDetail />} />
          <Route path="/events/:id/edit" element={<EventForm />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
    </div>
  );
}

import { CalendarCheck, Plus } from 'lucide-react';
import { Navigate } from 'react-router-dom';

export default App;
