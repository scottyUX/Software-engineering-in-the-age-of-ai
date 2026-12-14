export type RsvpStatus = 'yes' | 'no';

export interface Event {
  id: string;
  title: string;
  description: string;
  starts_at: string;
  location: string;
  capacity: number;
  created_at: string;
}

export interface EventWithCounts extends Event {
  yes_count: number;
  no_count: number;
}

export interface Rsvp {
  id: string;
  event_id: string;
  attendee_name: string;
  status: RsvpStatus;
  created_at: string;
}

export interface EventInput {
  title: string;
  description: string;
  starts_at: string;
  location: string;
  capacity: number;
}

export function formatDate(iso: string): string {
  return new Date(iso).toLocaleString(undefined, {
    weekday: 'short',
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: 'numeric',
    minute: '2-digit',
  });
}
