import type { Rsvp } from '@/types';

/** Error marker raised by the database capacity trigger (see supabase/migrations/*_enforce_rsvp_rules.sql). */
export const EVENT_FULL_CODE = 'event_full';
/** Error marker raised when an event's capacity is lowered below its current "yes" count. */
export const CAPACITY_BELOW_ATTENDEES_CODE = 'capacity_below_attendees';

export const EVENT_FULL_MESSAGE = 'Event full — this event has reached its capacity.';

/** Emails are compared and stored case-insensitively and without surrounding whitespace. */
export function normalizeEmail(email: string): string {
  return email.trim().toLowerCase();
}

export function countYes(rsvps: Pick<Rsvp, 'status'>[]): number {
  return rsvps.filter((r) => r.status === 'yes').length;
}

export function findExistingRsvp<T extends Pick<Rsvp, 'email'>>(
  rsvps: T[],
  email: string
): T | undefined {
  const target = normalizeEmail(email);
  return rsvps.find((r) => normalizeEmail(r.email) === target);
}

/**
 * Client-side pre-check (fast feedback only). The database trigger is the
 * source of truth, because this view of the RSVPs can be stale.
 */
export function wouldExceedCapacity(params: {
  existingStatus: 'yes' | 'no' | null;
  newStatus: 'yes' | 'no';
  yesCount: number;
  capacity: number;
}): boolean {
  const { existingStatus, newStatus, yesCount, capacity } = params;
  if (newStatus !== 'yes') return false;
  if (existingStatus === 'yes') return false; // already counted, keeps their spot
  return yesCount >= capacity;
}

/** Maps a Supabase/PostgREST error to a friendly message. */
export function rsvpErrorMessage(err: { message?: string; code?: string } | null): string {
  if (err?.message?.includes(EVENT_FULL_CODE)) return EVENT_FULL_MESSAGE;
  if (err?.code === '23505') {
    return 'An RSVP with this email already exists. Please submit again to update it.';
  }
  return 'Could not save your RSVP. Please try again.';
}

/** PostgreSQL "invalid_text_representation", e.g. a malformed UUID in the URL. */
export function isMalformedIdError(err: { code?: string } | null): boolean {
  return err?.code === '22P02';
}
