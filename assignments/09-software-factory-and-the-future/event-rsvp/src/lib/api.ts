import { supabase } from '@/lib/supabase';
import type { Event, RsvpStatus } from '@/lib/types';

export interface ApiResult<T> {
  data: T | null;
  error: string | null;
}

function friendlyError(err: { message: string }): string {
  const msg = err.message ?? '';
  if (msg.toLowerCase().includes('event full')) {
    return 'Event full: sorry, no more "yes" spots are left. You can still RSVP "no".';
  }
  if (msg.includes('Capacity below current RSVPs')) {
    const taken = msg.match(/\((\d+) yes\)/)?.[1];
    return `Capacity can't be lower than the ${taken ?? 'current number of'} people who already said yes.`;
  }
  if (msg.includes('Invalid RSVP')) {
    return 'Please enter your name and a valid email address.';
  }
  if (msg.toLowerCase().includes('duplicate key')) {
    return 'You already have an RSVP for this event.';
  }
  return 'Something went wrong. Please try again in a moment.';
}

export async function getEvents(): Promise<ApiResult<Event[]>> {
  const { data, error } = await supabase
    .from('events')
    .select('*, rsvps(*)')
    .order('starts_at', { ascending: true });
  if (error) return { data: null, error: friendlyError(error) };
  return { data: (data ?? []) as Event[], error: null };
}

export async function getEvent(id: string): Promise<ApiResult<Event>> {
  const { data, error } = await supabase
    .from('events')
    .select('*, rsvps(*)')
    .eq('id', id)
    .maybeSingle();
  if (error) return { data: null, error: friendlyError(error) };
  return { data: (data as Event) ?? null, error: null };
}

export async function createEvent(input: {
  title: string;
  description: string;
  starts_at: string;
  location: string;
  capacity: number;
}): Promise<ApiResult<Event>> {
  const { data, error } = await supabase
    .from('events')
    .insert(input)
    .select()
    .single();
  if (error) return { data: null, error: friendlyError(error) };
  return { data: data as Event, error: null };
}

export async function updateEvent(
  id: string,
  input: {
    title: string;
    description: string;
    starts_at: string;
    location: string;
    capacity: number;
  }
): Promise<ApiResult<Event>> {
  const { data, error } = await supabase
    .from('events')
    .update(input)
    .eq('id', id)
    .select()
    .single();
  if (error) return { data: null, error: friendlyError(error) };
  return { data: data as Event, error: null };
}

export async function deleteEvent(id: string): Promise<ApiResult<null>> {
  const { error } = await supabase.from('events').delete().eq('id', id);
  if (error) return { data: null, error: friendlyError(error) };
  return { data: null, error: null };
}

export async function upsertRsvp(
  eventId: string,
  attendeeName: string,
  attendeeEmail: string,
  status: RsvpStatus
): Promise<string | null> {
  const { error } = await supabase.from('rsvps').upsert(
    {
      event_id: eventId,
      attendee_name: attendeeName,
      attendee_email: attendeeEmail,
      status,
    },
    { onConflict: 'event_id,attendee_email' }
  );
  if (error) return friendlyError(error);
  return null;
}
