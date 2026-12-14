import { supabase } from './supabase';
import type { Event, EventInput, EventWithCounts, Rsvp, RsvpStatus } from './types';

export class EventFullError extends Error {
  constructor() {
    super('Event full');
    this.name = 'EventFullError';
  }
}

export async function fetchEvents(): Promise<EventWithCounts[]> {
  const { data, error } = await supabase
    .from('events')
    .select('id, title, description, starts_at, location, capacity, created_at, rsvps(status)')
    .order('starts_at', { ascending: true });

  if (error) throw new Error(`Could not load events: ${error.message}`);

  return (data ?? []).map((row) => {
    const rsvps = (row.rsvps ?? []) as { status: RsvpStatus }[];
    return {
      id: row.id,
      title: row.title,
      description: row.description,
      starts_at: row.starts_at,
      location: row.location,
      capacity: row.capacity,
      created_at: row.created_at,
      yes_count: rsvps.filter((r) => r.status === 'yes').length,
      no_count: rsvps.filter((r) => r.status === 'no').length,
    };
  });
}

export async function fetchEvent(id: string): Promise<EventWithCounts> {
  const events = await fetchEvents();
  const event = events.find((e) => e.id === id);
  if (!event) throw new Error('Event not found');
  return event;
}

export async function fetchRsvps(eventId: string): Promise<Rsvp[]> {
  const { data, error } = await supabase
    .from('rsvps')
    .select('id, event_id, attendee_name, status, created_at')
    .eq('event_id', eventId)
    .order('created_at', { ascending: false });

  if (error) throw new Error(`Could not load RSVPs: ${error.message}`);
  return data ?? [];
}

export async function createEvent(input: EventInput): Promise<Event> {
  const { data, error } = await supabase.from('events').insert(input).select().single();
  if (error) throw new Error(`Could not create event: ${error.message}`);
  return data as Event;
}

export async function updateEvent(id: string, input: EventInput): Promise<void> {
  const { error } = await supabase.from('events').update(input).eq('id', id);
  if (error) throw new Error(`Could not update event: ${error.message}`);
}

export async function deleteEvent(id: string): Promise<void> {
  const { error } = await supabase.from('events').delete().eq('id', id);
  if (error) throw new Error(`Could not delete event: ${error.message}`);
}

export async function submitRsvp(
  eventId: string,
  attendeeName: string,
  attendeeEmail: string,
  status: RsvpStatus
): Promise<void> {
  const { data, error } = await supabase.rpc('submit_rsvp', {
    p_event_id: eventId,
    p_attendee_name: attendeeName,
    p_attendee_email: attendeeEmail,
    p_status: status,
  });

  if (error) {
    if (error.message.toLowerCase().includes('event is full')) throw new EventFullError();
    throw new Error(`Could not save your RSVP: ${error.message}`);
  }

  if (data === false) throw new EventFullError();
}
