const pad = (n: number) => String(n).padStart(2, '0');

/**
 * Format an ISO timestamp for an <input type="datetime-local"> in the user's
 * LOCAL time zone. (`toISOString().slice(0, 16)` gives UTC, which shifted the
 * event by the UTC offset every time it was edited and saved.)
 */
export function toLocalInputValue(iso: string): string {
  const d = new Date(iso);
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(
    d.getMinutes()
  )}`;
}

export interface EventFieldsInput {
  title: string;
  startsAt: string; // datetime-local value
  location: string;
  capacity: string;
  /** Set when editing: current number of "yes" RSVPs and the original start time. */
  existing?: { yesCount: number; startsAt: string } | null;
  now?: Date;
}

export function validateEventFields(input: EventFieldsInput): Record<string, string> {
  const errors: Record<string, string> = {};
  const now = input.now ?? new Date();

  if (!input.title.trim()) errors.title = 'Please give your event a title.';
  if (!input.location.trim()) errors.location = 'Please add a location.';

  if (!input.startsAt) {
    errors.starts_at = 'Please pick a date and time.';
  } else {
    const when = new Date(input.startsAt);
    const unchanged =
      input.existing && toLocalInputValue(input.existing.startsAt) === input.startsAt;
    if (Number.isNaN(when.getTime())) errors.starts_at = 'Please pick a valid date and time.';
    else if (when.getTime() < now.getTime() && !unchanged)
      errors.starts_at = 'The event date must be in the future.';
  }

  const cap = Number(input.capacity);
  if (!input.capacity.trim()) errors.capacity = 'Please set a capacity.';
  else if (!Number.isInteger(cap) || cap < 1)
    errors.capacity = 'Capacity must be a whole number of at least 1.';
  else if (input.existing && cap < input.existing.yesCount)
    errors.capacity = `Capacity can't be lower than the ${input.existing.yesCount} people already going.`;

  return errors;
}
