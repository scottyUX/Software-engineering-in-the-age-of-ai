/**
 * Database-level regression tests. Runs the real Supabase migrations against an
 * in-process PostgreSQL (PGlite), so no network or Supabase credentials are needed.
 */
import { readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';
import { PGlite } from '@electric-sql/pglite';
import { describe, it, expect, beforeEach } from 'vitest';

const MIGRATIONS_DIR = join(__dirname, '..', 'supabase', 'migrations');
const migrationFiles = readdirSync(MIGRATIONS_DIR).filter((f) => f.endsWith('.sql')).sort();
const ORIGINAL = migrationFiles[0]; // Bolt-generated migration
const sql = (file: string) => readFileSync(join(MIGRATIONS_DIR, file), 'utf8');

async function freshDb(files: string[]) {
  const db = new PGlite();
  // Supabase roles referenced by GRANT statements.
  await db.exec(`CREATE ROLE anon; CREATE ROLE authenticated;`);
  for (const f of files) await db.exec(sql(f));
  return db;
}

async function createEvent(db: PGlite, capacity: number): Promise<string> {
  const res = await db.query<{ id: string }>(
    `INSERT INTO events (title, starts_at, location, capacity)
     VALUES ('Software Engineering Workshop', '2026-12-20T14:00:00+03:00', 'Istanbul', $1)
     RETURNING id`,
    [capacity]
  );
  return res.rows[0].id;
}

const rsvp = (db: PGlite, eventId: string, name: string, email: string, status: 'yes' | 'no') =>
  db.query(
    `INSERT INTO rsvps (event_id, attendee_name, email, status) VALUES ($1, $2, $3, $4)`,
    [eventId, name, email, status]
  );

const yesCount = async (db: PGlite, eventId: string) =>
  Number(
    (await db.query<{ n: number }>(
      `SELECT count(*)::int AS n FROM rsvps WHERE event_id = $1 AND status = 'yes'`,
      [eventId]
    )).rows[0].n
  );

describe('BEFORE fix: original Bolt migration only (documents the bugs)', () => {
  it('ISSUE-01: database accepts a 3rd "yes" on a capacity-2 event', async () => {
    const db = await freshDb([ORIGINAL]);
    const ev = await createEvent(db, 2);
    await rsvp(db, ev, 'Test User 1', 'test1@example.com', 'yes');
    await rsvp(db, ev, 'Test User 2', 'test2@example.com', 'yes');
    await rsvp(db, ev, 'Test User 3', 'test3@example.com', 'yes'); // no error
    expect(await yesCount(db, ev)).toBe(3);
  });

  it('ISSUE-02: capacity can be lowered below current yes count', async () => {
    const db = await freshDb([ORIGINAL]);
    const ev = await createEvent(db, 2);
    await rsvp(db, ev, 'Test User 1', 'test1@example.com', 'yes');
    await rsvp(db, ev, 'Test User 2', 'test2@example.com', 'yes');
    await db.query(`UPDATE events SET capacity = 1 WHERE id = $1`, [ev]); // no error
    expect(await yesCount(db, ev)).toBe(2);
  });

  it('ISSUE-03: same email with different case creates a duplicate RSVP', async () => {
    const db = await freshDb([ORIGINAL]);
    const ev = await createEvent(db, 5);
    await rsvp(db, ev, 'Test User 1', 'test1@example.com', 'yes');
    await rsvp(db, ev, 'Test User 1', 'TEST1@Example.com', 'yes'); // no error
    expect(await yesCount(db, ev)).toBe(2);
  });
});

describe('Migration safety on existing data', () => {
  it('keeps every row when case-variant duplicates already exist (no unique violation)', async () => {
    const db = await freshDb([ORIGINAL]);
    const ev = await createEvent(db, 10);
    // Two variants, neither normalized: a naive UPDATE would make both 'dup@example.com'.
    await rsvp(db, ev, 'Dup A', 'Dup@Example.com', 'yes');
    await rsvp(db, ev, 'Dup B', 'DUP@EXAMPLE.COM ', 'yes');
    // Normalized row + variant.
    await rsvp(db, ev, 'Race 1', 'race1@example.com', 'yes');
    await rsvp(db, ev, 'Race 1 caps', 'RACE1@EXAMPLE.COM', 'yes');
    await rsvp(db, ev, 'Single', '  Solo@Example.COM', 'no');

    for (const f of migrationFiles.slice(1)) await db.exec(sql(f)); // must not throw

    const rows = (
      await db.query<{ attendee_name: string; email: string }>(
        `SELECT attendee_name, email FROM rsvps ORDER BY created_at, id`
      )
    ).rows;
    expect(rows).toHaveLength(5); // nothing deleted
    const byName = Object.fromEntries(rows.map((r) => [r.attendee_name, r.email]));
    // Exactly one row of the group is normalized (oldest, ties broken by id); the other is kept as-is.
    const dupEmails = [byName['Dup A'], byName['Dup B']].sort();
    expect(dupEmails).toEqual(
      ['dup@example.com', byName['Dup A'] === 'dup@example.com' ? 'DUP@EXAMPLE.COM ' : 'Dup@Example.com'].sort()
    );
    expect(byName['Race 1']).toBe('race1@example.com'); // already normalized wins
    expect(byName['Race 1 caps']).toBe('RACE1@EXAMPLE.COM'); // kept as-is
    expect(byName['Single']).toBe('solo@example.com');
  });

  it('is safe to run twice (idempotent)', async () => {
    const db = await freshDb(migrationFiles);
    for (const f of migrationFiles.slice(1)) await db.exec(sql(f));
    const ev = await createEvent(db, 1);
    await rsvp(db, ev, 'A', 'a@example.com', 'yes');
    await expect(rsvp(db, ev, 'B', 'b@example.com', 'yes')).rejects.toThrow(/event_full/);
  });

  it('existing over-capacity events stay as they are, but accept no new "yes"', async () => {
    const db = await freshDb([ORIGINAL]);
    const ev = await createEvent(db, 1);
    await rsvp(db, ev, 'A', 'a@example.com', 'yes');
    await rsvp(db, ev, 'B', 'b@example.com', 'yes'); // 2 / 1 before the fix
    for (const f of migrationFiles.slice(1)) await db.exec(sql(f));
    expect(await yesCount(db, ev)).toBe(2);
    await expect(rsvp(db, ev, 'C', 'c@example.com', 'yes')).rejects.toThrow(/event_full/);
    await db.query(`UPDATE rsvps SET attendee_name = 'A renamed' WHERE email = 'a@example.com'`); // yes->yes ok
  });
});

describe('AFTER fix: with enforce_rsvp_rules migration', () => {
  let db: PGlite;
  let ev: string;
  beforeEach(async () => {
    db = await freshDb(migrationFiles);
    ev = await createEvent(db, 2);
  });

  it('accepts users 1 and 2, rejects user 3 with event_full', async () => {
    await rsvp(db, ev, 'Test User 1', 'test1@example.com', 'yes');
    await rsvp(db, ev, 'Test User 2', 'test2@example.com', 'yes');
    await expect(rsvp(db, ev, 'Test User 3', 'test3@example.com', 'yes')).rejects.toThrow(/event_full/);
    expect(await yesCount(db, ev)).toBe(2);
  });

  it('always allows "no" RSVPs, even when full', async () => {
    await rsvp(db, ev, 'A', 'a@example.com', 'yes');
    await rsvp(db, ev, 'B', 'b@example.com', 'yes');
    await rsvp(db, ev, 'C', 'c@example.com', 'no');
    expect(await yesCount(db, ev)).toBe(2);
  });

  it('blocks no -> yes when full, allows it after a spot frees up', async () => {
    await rsvp(db, ev, 'A', 'a@example.com', 'yes');
    await rsvp(db, ev, 'B', 'b@example.com', 'yes');
    await rsvp(db, ev, 'C', 'c@example.com', 'no');
    await expect(
      db.query(`UPDATE rsvps SET status = 'yes' WHERE email = 'c@example.com'`)
    ).rejects.toThrow(/event_full/);
    await db.query(`UPDATE rsvps SET status = 'no' WHERE email = 'a@example.com'`); // yes -> no
    await db.query(`UPDATE rsvps SET status = 'yes' WHERE email = 'c@example.com'`);
    expect(await yesCount(db, ev)).toBe(2);
  });

  it('lets an existing "yes" update their name without counting twice', async () => {
    await rsvp(db, ev, 'A', 'a@example.com', 'yes');
    await rsvp(db, ev, 'B', 'b@example.com', 'yes');
    await db.query(`UPDATE rsvps SET attendee_name = 'A2', status = 'yes' WHERE email = 'a@example.com'`);
    expect(await yesCount(db, ev)).toBe(2);
  });

  it('rejects lowering capacity below current yes count; allows equal or higher', async () => {
    await rsvp(db, ev, 'A', 'a@example.com', 'yes');
    await rsvp(db, ev, 'B', 'b@example.com', 'yes');
    await expect(db.query(`UPDATE events SET capacity = 1 WHERE id = $1`, [ev])).rejects.toThrow(
      /capacity_below_attendees/
    );
    await db.query(`UPDATE events SET capacity = 2 WHERE id = $1`, [ev]);
    await db.query(`UPDATE events SET capacity = 5 WHERE id = $1`, [ev]);
  });

  it('normalizes email so case variants hit the unique constraint', async () => {
    await rsvp(db, ev, 'Test User 1', '  Test1@Example.COM ', 'yes');
    const stored = await db.query<{ email: string }>(`SELECT email FROM rsvps`);
    expect(stored.rows[0].email).toBe('test1@example.com');
    await expect(rsvp(db, ev, 'Test User 1', 'TEST1@example.com', 'no')).rejects.toThrow(/duplicate key/);
  });

  it('rejects whitespace-only names and titles', async () => {
    await expect(rsvp(db, ev, '   ', 'x@example.com', 'no')).rejects.toThrow(/rsvps_name_not_blank/);
    await expect(
      db.query(`INSERT INTO events (title, starts_at, location, capacity) VALUES ('  ', now(), 'X', 1)`)
    ).rejects.toThrow(/events_title_not_blank/);
  });

  it('keeps the original constraints: capacity > 0 and status yes/no', async () => {
    await expect(
      db.query(`INSERT INTO events (title, starts_at, location, capacity) VALUES ('T', now(), 'X', 0)`)
    ).rejects.toThrow(/check/);
    await expect(rsvp(db, ev, 'A', 'a@example.com', 'maybe' as 'yes')).rejects.toThrow(/check/);
  });

  it('deleting an event cascades to its RSVPs', async () => {
    await rsvp(db, ev, 'A', 'a@example.com', 'yes');
    await db.query(`DELETE FROM events WHERE id = $1`, [ev]);
    const left = await db.query(`SELECT 1 FROM rsvps`);
    expect(left.rows).toHaveLength(0);
  });
});
