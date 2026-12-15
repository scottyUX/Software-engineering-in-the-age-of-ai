export interface Event {
  id: string;
  title: string;
  description: string;
  starts_at: string;
  location: string;
  capacity: number;
  created_at: string;
  updated_at: string;
}

export interface Rsvp {
  id: string;
  event_id: string;
  attendee_name: string;
  attendee_email: string;
  status: 'yes' | 'no';
  created_at: string;
  updated_at: string;
}

export interface EventWithCounts extends Event {
  yes_count: number;
  no_count: number;
}

export interface EventInput {
  title: string;
  description: string;
  starts_at: string;
  location: string;
  capacity: number;
}

export interface RsvpInput {
  attendee_name: string;
  attendee_email: string;
  status: 'yes' | 'no';
}