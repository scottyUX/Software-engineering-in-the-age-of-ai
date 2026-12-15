import { useState } from 'react';
import { CalendarCheck } from 'lucide-react';
import EventsList from './pages/EventsList';
import EventDetail from './pages/EventDetail';
import CreateEvent from './pages/CreateEvent';
import { isSupabaseConfigured } from './lib/supabase';

type View = { page: 'list' } | { page: 'create' } | { page: 'detail'; id: string };

export default function App() {
  const [view, setView] = useState<View>({ page: 'list' });

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <header className="border-b border-slate-200 bg-white/80 backdrop-blur">
        <div className="mx-auto flex max-w-5xl items-center gap-3 px-4 py-4 sm:px-6">
          <button
            onClick={() => setView({ page: 'list' })}
            className="flex items-center gap-2.5 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-teal-600"
          >
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-teal-600 text-white">
              <CalendarCheck size={19} />
            </span>
            <span className="text-lg font-bold tracking-tight">RSVPly</span>
          </button>
          <span className="ml-auto text-xs text-slate-400">Plan events, collect RSVPs</span>
        </div>
      </header>

      <main className="mx-auto max-w-5xl px-4 py-8 sm:px-6">
        {!isSupabaseConfigured ? (
          <div className="rounded-2xl border border-amber-200 bg-amber-50 p-6 text-sm text-amber-900">
            <h2 className="text-base font-semibold">Supabase environment variables missing</h2>
            <p className="mt-1">
              Copy <code>.env.example</code> to <code>.env</code> and set{' '}
              <code>VITE_SUPABASE_URL</code> and <code>VITE_SUPABASE_ANON_KEY</code>, then restart the dev server.
            </p>
          </div>
        ) : (
          <>
            {view.page === 'list' && (
              <EventsList onOpen={(id) => setView({ page: 'detail', id })} onCreate={() => setView({ page: 'create' })} />
            )}
            {view.page === 'create' && (
              <CreateEvent onBack={() => setView({ page: 'list' })} onCreated={(id) => setView({ page: 'detail', id })} />
            )}
            {view.page === 'detail' && <EventDetail id={view.id} onBack={() => setView({ page: 'list' })} />}
          </>
        )}
      </main>

      <footer className="pb-8 text-center text-xs text-slate-400">RSVPly — simple event invitations</footer>
    </div>
  );
}
