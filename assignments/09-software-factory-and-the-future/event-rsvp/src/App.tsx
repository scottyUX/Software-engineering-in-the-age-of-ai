import { BrowserRouter, Link, Route, Routes } from 'react-router-dom';
import { CalendarDays, CalendarPlus } from 'lucide-react';
import EventsListPage from '@/pages/EventsListPage';
import EventDetailPage from '@/pages/EventDetailPage';
import EventCreatePage from '@/pages/EventCreatePage';
import EventEditPage from '@/pages/EventEditPage';

export default function App() {
  return (
    <BrowserRouter>
      <div className="min-h-screen bg-slate-50 text-slate-900">
        <header className="sticky top-0 z-10 border-b border-slate-200 bg-white/90 backdrop-blur">
          <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-4 sm:px-6">
            <Link to="/" className="inline-flex items-center gap-2 text-lg font-bold text-slate-900">
              <span className="inline-flex h-8 w-8 items-center justify-center rounded-lg bg-teal-600 text-white">
                <CalendarDays className="h-4.5 w-4.5" />
              </span>
              EventRSVP
            </Link>
            <Link
              to="/events/new"
              className="inline-flex items-center gap-2 rounded-lg bg-teal-600 px-4 py-2 text-sm font-semibold text-white shadow-sm transition hover:bg-teal-700"
            >
              <CalendarPlus className="h-4 w-4" />
              Create event
            </Link>
          </div>
        </header>
        <main className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
          <Routes>
            <Route path="/" element={<EventsListPage />} />
            <Route path="/events/new" element={<EventCreatePage />} />
            <Route path="/events/:id" element={<EventDetailPage />} />
            <Route path="/events/:id/edit" element={<EventEditPage />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  );
}