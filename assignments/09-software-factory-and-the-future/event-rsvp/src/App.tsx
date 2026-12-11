import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { CalendarDays } from 'lucide-react';
import EventsListPage from '@/pages/EventsListPage';
import EventDetailPage from '@/pages/EventDetailPage';
import CreateEventPage from '@/pages/CreateEventPage';

function Header() {
  return (
    <header className="sticky top-0 z-40 border-b border-stone-200 bg-white/90 backdrop-blur">
      <div className="mx-auto flex max-w-5xl items-center justify-between px-4 py-4 sm:px-6">
        <a href="/events" className="inline-flex items-center gap-2.5">
          <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-teal-700 text-white">
            <CalendarDays className="h-5 w-5" aria-hidden />
          </span>
          <span className="font-display text-lg font-bold tracking-tight text-stone-900">
            Gatherly
          </span>
        </a>
        <a
          href="/events/new"
          className="btn-primary"
        >
          Create event
        </a>
      </div>
    </header>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <div className="flex min-h-screen flex-col">
        <Header />
        <main className="mx-auto w-full max-w-5xl flex-1 px-4 py-8 sm:px-6">
          <Routes>
            <Route path="/" element={<Navigate to="/events" replace />} />
            <Route path="/events" element={<EventsListPage />} />
            <Route path="/events/new" element={<CreateEventPage />} />
            <Route path="/events/:id" element={<EventDetailPage />} />
            <Route path="*" element={<Navigate to="/events" replace />} />
          </Routes>
        </main>
        <footer className="border-t border-stone-200 py-6 text-center text-sm text-stone-500">
          Gatherly — simple event RSVPs
        </footer>
      </div>
    </BrowserRouter>
  );
}
