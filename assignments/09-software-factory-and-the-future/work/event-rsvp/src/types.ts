export type RsvpStatus = 'yes' | 'no';

export interface Event {
  id: string;
  title: string;
  description: string | null;
  location: string;
  starts_at: string;
  capacity: number;
  created_at: string;
}

export interface Rsvp {
  id: string;
  event_id: string;
  name: string;
  status: RsvpStatus;
  created_at: string;
}
