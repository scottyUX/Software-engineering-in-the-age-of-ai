import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import './index.css';

const root = createRoot(document.getElementById('root')!);

function showStartupError(message: string) {
  root.render(
    <main className="mx-auto max-w-xl p-8">
      <h1 className="text-2xl font-bold text-slate-900">
        EventRSVP could not start
      </h1>
      <p role="alert" className="mt-4 rounded-lg border border-rose-200 bg-rose-50 p-4 text-rose-700">
        {message}
      </p>
    </main>
  );
}

if (!import.meta.env.VITE_SUPABASE_URL?.trim() ||
    !import.meta.env.VITE_SUPABASE_ANON_KEY?.trim()) {
  showStartupError(
    'Missing Supabase configuration. Copy .env.example to .env, enter your project URL and public key, then restart the server.'
  );
} else {
  import('./App')
    .then(({ default: App }) => {
      root.render(
        <StrictMode>
          <App />
        </StrictMode>
      );
    })
    .catch(() => {
      showStartupError('Application initialization failed. Check your configuration and restart the server.');
    });
}
