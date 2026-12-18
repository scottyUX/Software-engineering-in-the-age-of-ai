export type RsvpStatus = 'yes' | 'no';

export interface Event {
  id: string;
  title: string;
  description: string;
  starts_at: string;
  location: string;
  capacity: number;
  created_at: string;
  updated_at: string;
  rsvps?: Rsvp[];
}

export interface Rsvp {
  id: string;
  event_id: string;
  attendee_name: string;
  attendee_email: string;
  status: RsvpStatus;
  created_at: string;
  updated_at: string;
}

export interface EventInput {
  title: string;
  description: string;
  starts_at: string;
  location: string;
  capacity: number;
}
