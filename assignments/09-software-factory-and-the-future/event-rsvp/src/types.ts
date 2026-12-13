export interface Event {
  id: string;
  title: string;
  description: string | null;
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
  email: string;
  status: 'yes' | 'no';
  created_at: string;
}
