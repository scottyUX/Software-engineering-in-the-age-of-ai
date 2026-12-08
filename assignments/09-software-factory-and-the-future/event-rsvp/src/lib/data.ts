import { supabase } from './supabase';
import type { Event, EventInput, EventWithCounts, Rsvp, RsvpInput } from '@/types';

export class AppError extends Error {
  friendly: string;
  constructor(friendly: string) {
    super(friendly);
    this.friendly = friendly;
  }
}

function friendlyError(error: { message: string }): never {
  const msg = error.message || '';
  if (msg.includes('Capacity cannot be lower than confirmed attendance')) {
    throw new AppError('Capacity cannot be lower than confirmed attendance.');
  }
  if (msg.includes('Event full')) {
    throw new AppError('Event full — this event has reached its capacity.');
  }
  if (msg.includes('duplicate key') || msg.includes('rsvps_event_email_key')) {
    throw new AppError('This email already has an RSVP for this event.');
  }
  if (msg.includes('Failed to fetch') || msg.includes('network')) {
    throw new AppError('Could not reach the server. Please check your connection and try again.');
  }
  throw new AppError('Something went wrong. Please try again.');
}

export async function fetchEvents(): Promise<EventWithCounts[]> {
  const { data, error } = await supabase
    .from('events')
    .select('id, title, description, starts_at, location, capacity, created_at, updated_at, rsvps(status)')
    .order('starts_at', { ascending: true });
  if (error) friendlyError(error);

  return (data ?? []).map((row: Event & { rsvps: Array<{ status: string }> }) => {
    const { rsvps, ...event } = row;
    const list: Array<{ status: string }> = rsvps ?? [];
    return {
      ...event,
      yes_count: list.filter((r) => r.status === 'yes').length,
      no_count: list.filter((r) => r.status === 'no').length,
    };
  });
}

export async function fetchEvent(id: string): Promise<{ event: EventWithCounts; rsvps: Rsvp[] } | null> {
  const { data, error } = await supabase
    .from('events')
    .select('id, title, description, starts_at, location, capacity, created_at, updated_at, rsvps(id, event_id, attendee_name, attendee_email, status, created_at, updated_at)')
    .eq('id', id)
    .maybeSingle();
  if (error) friendlyError(error);
  if (!data) return null;

  const { rsvps, ...event } = data as Event & { rsvps: Rsvp[] };
  const list: Rsvp[] = rsvps ?? [];
  return {
    event: {
      ...event,
      yes_count: list.filter((r) => r.status === 'yes').length,
      no_count: list.filter((r) => r.status === 'no').length,
    },
    rsvps: list.sort((a, b) => a.created_at.localeCompare(b.created_at)),
  };
}

export async function createEvent(input: EventInput): Promise<Event> {
  const { data, error } = await supabase.from('events').insert(input).select().single();
  if (error) friendlyError(error);
  return data;
}

export async function updateEvent(id: string, input: EventInput): Promise<Event> {
  const { data, error } = await supabase
    .from('events')
    .update({ ...input, updated_at: new Date().toISOString() })
    .eq('id', id)
    .select()
    .single();
  if (error) friendlyError(error);
  return data;
}

export async function deleteEvent(id: string): Promise<void> {
  const { error } = await supabase.from('events').delete().eq('id', id);
  if (error) friendlyError(error);
}

export async function submitRsvp(eventId: string, existingId: string | null, input: RsvpInput): Promise<void> {
  if (existingId) {
    const { error } = await supabase
      .from('rsvps')
      .update({ ...input, updated_at: new Date().toISOString() })
      .eq('id', existingId);
    if (error) friendlyError(error);
    return;
  }
  const { error } = await supabase.from('rsvps').insert({ event_id: eventId, ...input });
  if (error) friendlyError(error);
}