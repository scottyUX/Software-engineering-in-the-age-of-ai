export interface EventFormValues {
  title: string;
  startsAt: string;
  location: string;
  capacity: string;
}

/**
 * Validates the create/edit event form. `currentYesCount` is passed when
 * editing so capacity cannot be lowered below people already going.
 */
export function validateEventForm(
  values: EventFormValues,
  currentYesCount = 0
): Record<string, string> {
  const errors: Record<string, string> = {};
  if (!values.title.trim()) errors.title = 'Please enter a title for the event.';
  if (!values.startsAt) {
    errors.startsAt = 'Please pick a date and time.';
  } else if (Number.isNaN(new Date(values.startsAt).getTime())) {
    errors.startsAt = 'Please pick a valid date and time.';
  }
  if (!values.location.trim()) errors.location = 'Please enter a location.';
  if (!values.capacity.trim()) {
    errors.capacity = 'Please set a capacity.';
  } else {
    const n = Number(values.capacity);
    if (!Number.isInteger(n) || n < 1) {
      errors.capacity = 'Capacity must be a whole number of at least 1.';
    } else if (n < currentYesCount) {
      errors.capacity = `Capacity can't be lower than the ${currentYesCount} people already going.`;
    }
  }
  return errors;
}
