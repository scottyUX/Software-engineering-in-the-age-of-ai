export interface EventWithCounts {
  id: number;
  title: string;
  description: string;
  dateTime: string;
  location: string;
  capacity: number;
  createdAt: string;
  yesCount: number;
  noCount: number;
  isFull: boolean;
}

export interface Rsvp {
  id: number;
  eventId: number;
  name: string;
  email: string;
  status: 'yes' | 'no';
  createdAt: string;
  updatedAt?: string;
}

export interface EventDetail {
  event: EventWithCounts;
  rsvps: Rsvp[];
}

export interface EventInput {
  title: string;
  description: string;
  dateTime: string;
  location: string;
  capacity: string | number;
}

export class ApiError extends Error {
  status: number;
  fieldErrors: Record<string, string>;

  constructor(status: number, message: string, fieldErrors: Record<string, string> = {}) {
    super(message);
    this.status = status;
    this.fieldErrors = fieldErrors;
  }
}

async function request<T>(url: string, options?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(url, {
      headers: { 'Content-Type': 'application/json' },
      ...options,
    });
  } catch {
    throw new ApiError(0, 'Could not reach the server. Please try again.');
  }
  const body = await res.json().catch(() => ({}));
  if (!res.ok) {
    const message =
      typeof body.error === 'string'
        ? body.error
        : 'Something went wrong. Please try again.';
    throw new ApiError(res.status, message, body.errors ?? {});
  }
  return body as T;
}

export const api = {
  listEvents: () => request<{ events: EventWithCounts[] }>('/api/events'),
  getEvent: (id: number | string) => request<EventDetail>(`/api/events/${id}`),
  createEvent: (input: EventInput) =>
    request<{ event: EventWithCounts }>('/api/events', {
      method: 'POST',
      body: JSON.stringify(input),
    }),
  updateEvent: (id: number | string, input: EventInput) =>
    request<{ event: EventWithCounts }>(`/api/events/${id}`, {
      method: 'PUT',
      body: JSON.stringify(input),
    }),
  deleteEvent: (id: number | string) =>
    request<{ ok: boolean }>(`/api/events/${id}`, { method: 'DELETE' }),
  createRsvp: (eventId: number | string, input: { name: string; email: string; status: 'yes' | 'no' }) =>
    request<{ rsvp: Rsvp; event: EventWithCounts }>(`/api/events/${eventId}/rsvps`, {
      method: 'POST',
      body: JSON.stringify(input),
    }),
};

export function formatDateTime(iso: string): string {
  const d = new Date(iso);
  if (isNaN(d.getTime())) return iso;
  return d.toLocaleString(undefined, {
    weekday: 'short',
    month: 'short',
    day: 'numeric',
    year: 'numeric',
    hour: 'numeric',
    minute: '2-digit',
  });
}

export function formatDateTimeInput(iso: string): string {
  const d = new Date(iso);
  if (isNaN(d.getTime())) return '';
  const pad = (n: number) => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
}
