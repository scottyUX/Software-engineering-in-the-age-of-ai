import { describe, expect, it } from 'vitest';
import { toLocalInputValue, validateEventFields } from './validation';

// Run with TZ=Europe/Istanbul (UTC+3) via the npm script so the time-zone bug is visible.
describe('toLocalInputValue', () => {
  it('round-trips a datetime-local value without shifting it', () => {
    const typed = '2026-12-05T19:00';
    const stored = new Date(typed).toISOString();
    expect(toLocalInputValue(stored)).toBe(typed);
    // saving again without changes keeps the same instant
    expect(new Date(toLocalInputValue(stored)).toISOString()).toBe(stored);
  });

  it('the generated code (toISOString().slice) shifted the time in UTC+3', () => {
    const stored = new Date('2026-12-05T19:00').toISOString();
    expect(new Date(stored).toISOString().slice(0, 16)).toBe('2026-12-05T16:00');
  });
});

describe('validateEventFields', () => {
  const now = new Date('2026-11-29T12:00:00Z');
  const base = { title: 'Meetup', location: 'Lab', capacity: '10', startsAt: '2026-12-05T19:00', now };

  it('accepts a valid new event', () => {
    expect(validateEventFields(base)).toEqual({});
  });

  it('rejects a new event in the past', () => {
    expect(validateEventFields({ ...base, startsAt: '2020-01-01T10:00' }).starts_at).toMatch(/future/);
  });

  it('allows editing other fields of an event whose (unchanged) date has passed', () => {
    const past = new Date('2026-11-01T10:00').toISOString();
    const errors = validateEventFields({
      ...base,
      startsAt: toLocalInputValue(past),
      existing: { yesCount: 0, startsAt: past },
    });
    expect(errors).toEqual({});
  });

  it('rejects lowering capacity below the current yes count', () => {
    const errors = validateEventFields({
      ...base,
      capacity: '2',
      existing: { yesCount: 5, startsAt: new Date('2026-12-05T19:00').toISOString() },
    });
    expect(errors.capacity).toMatch(/5 people already going/);
  });

  it('rejects blank fields and non-integer capacity', () => {
    const errors = validateEventFields({ ...base, title: ' ', location: '', capacity: '2.5' });
    expect(Object.keys(errors).sort()).toEqual(['capacity', 'location', 'title']);
  });
});
