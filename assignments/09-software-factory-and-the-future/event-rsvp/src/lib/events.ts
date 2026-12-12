import { supabase } from './supabase';

export type EventRow = {
  id: string;
  title: string;
  description: string;
  starts_at: string;
  location: string;
  capacity: number;
  created_at: string;
};

export type RsvpRow = {
  id: string;
  event_id: string;
  attendee_name: string;
  attendee_email: string;
  status: 'yes' | 'no';
  created_at: string;
};

export type EventWithCounts = EventRow & {
  yes_count: number;
  rsvp_count: number;
  rsvps: Array<Pick<RsvpRow, 'id' | 'attendee_name' | 'status' | 'created_at'>>;
};

export async function fetchEvents(): Promise<EventWithCounts[]> {
  const { data, error } = await supabase
    .from('events')
    .select('*, rsvps(status)')
    .order('starts_at', { ascending: true });

  if (error) throw error;
  if (!data) return [];

  return (data as Array<EventRow & { rsvps: Array<{ status: string }> | null }>).map((row) => {
    const rsvps = row.rsvps ?? [];
    const { rsvps: _ignored, ...event } = row;
    void _ignored;
    return {
      ...event,
      yes_count: rsvps.filter((r) => r.status === 'yes').length,
      rsvp_count: rsvps.length,
    } as EventWithCounts;
  });
}

export async function fetchEvent(id: string): Promise<EventWithCounts | null> {
  const { data, error } = await supabase
    .from('events')
    .select('*, rsvps(id, attendee_name, status, created_at)')
    .eq('id', id)
    .maybeSingle();

  if (error) throw error;
  if (!data) return null;

  const row = data as Omit<EventRow, 'rsvps'> & {
    rsvps: Array<Pick<RsvpRow, 'id' | 'attendee_name' | 'status' | 'created_at'>> | null;
  };
  const rsvps = row.rsvps ?? [];
  rsvps.sort((a, b) => a.created_at.localeCompare(b.created_at));
  const { rsvps: _ignored, ...event } = row;
  void _ignored;

  return {
    ...event,
    rsvps,
    yes_count: rsvps.filter((r) => r.status === 'yes').length,
    rsvp_count: rsvps.length,
  } as EventWithCounts;
}

export type EventInput = {
  title: string;
  description: string;
  starts_at: string;
  location: string;
  capacity: number;
};

export async function createEvent(input: EventInput): Promise<EventRow> {
  const { data, error } = await supabase.from('events').insert(input).select().single();
  if (error) throw error;
  return data as EventRow;
}

export async function updateEvent(id: string, input: EventInput): Promise<void> {
  const { error } = await supabase.from('events').update(input).eq('id', id);
  if (error) throw error;
}

export async function deleteEvent(id: string): Promise<void> {
  const { error } = await supabase.from('events').delete().eq('id', id);
  if (error) throw error;
}

// Emails are private: anon has no SELECT on attendee_email (see lock_down_rsvps migration).
export type PublicRsvp = Omit<RsvpRow, 'attendee_email'>;

export async function fetchRsvps(eventId: string): Promise<PublicRsvp[]> {
  const { data, error } = await supabase
    .from('rsvps')
    .select('id, event_id, attendee_name, status, created_at')
    .eq('event_id', eventId)
    .order('created_at', { ascending: true });

  if (error) throw error;
  return (data ?? []) as PublicRsvp[];
}

export type RsvpInput = {
  name: string;
  email: string;
  status: 'yes' | 'no';
};

export async function submitRsvp(eventId: string, input: RsvpInput): Promise<RsvpRow> {
  const { data, error } = await supabase.rpc('submit_rsvp', {
    p_event_id: eventId,
    p_attendee_name: input.name,
    p_attendee_email: input.email,
    p_status: input.status,
  });
  if (error) throw error;
  return data as RsvpRow;
}

export const EMAIL_RE = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;

export function formatDateTime(iso: string): string {
  return new Date(iso).toLocaleString(undefined, {
    weekday: 'short',
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: 'numeric',
    minute: '2-digit',
  });
}

/** Convert a DB timestamp to the value shape used by <input type="datetime-local">. */
export function toDatetimeLocalValue(iso: string): string {
  const d = new Date(iso);
  const pad = (n: number) => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

/** Turn a Supabase error into a friendly, human-readable message. */
export function friendlyError(err: unknown): string {
  const message = err instanceof Error ? err.message : String(err);
  const code = message.split(':')[0];
  const known: Record<string, string> = {
    EVENT_FULL: 'Sorry, this event is full — no more "yes" spots are left.',
    INVALID_EMAIL: 'Please enter a valid email address.',
    MISSING_NAME: 'Please enter your name.',
    INVALID_STATUS: 'Please choose Yes or No.',
    NOT_FOUND: 'This event no longer exists.',
  };
  if (known[code]) return known[code];
  if (message.includes('duplicate key')) {
    return 'You already have an RSVP for this event with that email.';
  }
  if (message.includes('Failed to fetch') || message.includes('network')) {
    return 'Could not reach the server. Check your connection and try again.';
  }
  return 'Something went wrong. Please try again.';
}
