import type { Event, Rsvp } from '@/types';

export type RsvpStatus = 'yes' | 'no';

export function formatEventDate(iso: string): string {
  return new Date(iso).toLocaleString(undefined, {
    weekday: 'long',
    month: 'long',
    day: 'numeric',
    year: 'numeric',
    hour: 'numeric',
    minute: '2-digit',
  });
}

export function isUpcoming(event: Event): boolean {
  return new Date(event.starts_at).getTime() > Date.now();
}

export function countRsvps(rsvps: Rsvp[]): { attending: number; declined: number } {
  let attending = 0;
  let declined = 0;
  for (const r of rsvps) {
    if (r.status === 'yes') attending += 1;
    else declined += 1;
  }
  return { attending, declined };
}

export function isEventFull(event: Event, attending: number): boolean {
  return event.capacity > 0 && attending >= event.capacity;
}

export const STATUS_OPTIONS: { value: RsvpStatus; label: string }[] = [
  { value: 'yes', label: "Yes, I'll be there" },
  { value: 'no', label: 'No, I can\'t make it' },
];
