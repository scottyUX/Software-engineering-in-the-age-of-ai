import { describe, it, expect } from 'vitest';
import {
  normalizeEmail,
  findExistingRsvp,
  wouldExceedCapacity,
  rsvpErrorMessage,
  EVENT_FULL_MESSAGE,
  countYes,
  isMalformedIdError,
} from '@/lib/rsvp';
import { validateEventForm } from '@/lib/eventValidation';
import { isValidEmail } from '@/lib/validation';

describe('normalizeEmail / findExistingRsvp', () => {
  it('trims and lower-cases', () => {
    expect(normalizeEmail('  Test1@Example.COM ')).toBe('test1@example.com');
  });
  it('finds an existing RSVP regardless of case', () => {
    const rsvps = [{ email: 'test1@example.com' }];
    expect(findExistingRsvp(rsvps, 'TEST1@example.com ')).toBe(rsvps[0]);
  });
});

describe('wouldExceedCapacity (client pre-check)', () => {
  const base = { yesCount: 2, capacity: 2 };
  it('blocks a new yes when full', () => {
    expect(wouldExceedCapacity({ ...base, existingStatus: null, newStatus: 'yes' })).toBe(true);
  });
  it('blocks no -> yes when full', () => {
    expect(wouldExceedCapacity({ ...base, existingStatus: 'no', newStatus: 'yes' })).toBe(true);
  });
  it('allows yes -> yes (re-submit) and any no', () => {
    expect(wouldExceedCapacity({ ...base, existingStatus: 'yes', newStatus: 'yes' })).toBe(false);
    expect(wouldExceedCapacity({ ...base, existingStatus: null, newStatus: 'no' })).toBe(false);
  });
  it('allows a yes when a spot is free', () => {
    expect(wouldExceedCapacity({ yesCount: 1, capacity: 2, existingStatus: null, newStatus: 'yes' })).toBe(false);
  });
  it('countYes counts only yes', () => {
    expect(countYes([{ status: 'yes' }, { status: 'no' }, { status: 'yes' }])).toBe(2);
  });
});

describe('rsvpErrorMessage', () => {
  it('maps the database event_full error to the friendly message', () => {
    expect(rsvpErrorMessage({ message: 'event_full: event x has reached its capacity of 2' })).toBe(
      EVENT_FULL_MESSAGE
    );
  });
  it('falls back to a generic message', () => {
    expect(rsvpErrorMessage({ message: 'network' })).toMatch(/Could not save/);
  });
});

describe('validateEventForm', () => {
  const ok = { title: 'T', startsAt: '2026-12-20T14:00', location: 'Istanbul', capacity: '2' };
  it('accepts valid input', () => {
    expect(validateEventForm(ok)).toEqual({});
  });
  it.each([
    ['empty title', { title: '' }, 'title'],
    ['whitespace title', { title: '   ' }, 'title'],
    ['whitespace location', { location: '  ' }, 'location'],
    ['missing date', { startsAt: '' }, 'startsAt'],
    ['invalid date', { startsAt: 'not-a-date' }, 'startsAt'],
    ['negative capacity', { capacity: '-1' }, 'capacity'],
    ['zero capacity', { capacity: '0' }, 'capacity'],
    ['decimal capacity', { capacity: '2.5' }, 'capacity'],
  ])('rejects %s', (_label, patch, field) => {
    expect(validateEventForm({ ...ok, ...patch })).toHaveProperty(field);
  });
  it('rejects capacity below current yes count when editing', () => {
    expect(validateEventForm({ ...ok, capacity: '1' }, 2).capacity).toMatch(/already going/);
    expect(validateEventForm({ ...ok, capacity: '2' }, 2)).toEqual({});
  });
});

describe('isValidEmail (generated)', () => {
  it.each(['test1@example.com', ' a@b.co '])('accepts %s', (e) => expect(isValidEmail(e)).toBe(true));
  it.each(['', 'abc', 'a@b', 'a b@c.com'])('rejects %s', (e) => expect(isValidEmail(e)).toBe(false));
});

describe('isMalformedIdError', () => {
  it('detects PostgreSQL invalid uuid errors (22P02)', () => {
    expect(isMalformedIdError({ code: '22P02' })).toBe(true);
    expect(isMalformedIdError({ code: 'PGRST116' })).toBe(false);
    expect(isMalformedIdError(null)).toBe(false);
  });
});
