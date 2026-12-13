// Real multi-connection concurrency test for the capacity trigger.
import EmbeddedPostgres from 'embedded-postgres';
import pg from 'pg';
import { readFileSync, readdirSync, rmSync } from 'node:fs';
import { join } from 'node:path';

const migDir = process.argv[2];
const files = readdirSync(migDir).filter(f => f.endsWith('.sql')).sort();
const dataDir = join(process.cwd(), 'pgdata');
rmSync(dataDir, { recursive: true, force: true });
// Throw-away local test server on localhost only; 'pw' is not a real credential.
const server = new EmbeddedPostgres({ databaseDir: dataDir, user: 'postgres', password: 'pw', port: 54329, persistent: false });
await server.initialise(); await server.start();

async function run(label, migs, capacity, clients) {
  await server.dropDatabase('t').catch(() => {}); await server.createDatabase('t');
  const cfg = { host: 'localhost', port: 54329, user: 'postgres', password: 'pw', database: 't' };
  const admin = new pg.Client(cfg); await admin.connect();
  await admin.query(`CREATE ROLE anon; CREATE ROLE authenticated;`).catch(() => {});
  for (const f of migs) await admin.query(readFileSync(join(migDir, f), 'utf8'));
  const { rows: [ev] } = await admin.query(`INSERT INTO events (title, starts_at, location, capacity) VALUES ('Race', now(), 'X', $1) RETURNING id`, [capacity]);
  // N separate connections, each in its own transaction, released together.
  const conns = await Promise.all(Array.from({ length: clients }, async () => { const c = new pg.Client(cfg); await c.connect(); return c; }));
  await Promise.all(conns.map(c => c.query('BEGIN')));
  const results = await Promise.allSettled(conns.map((c, i) =>
    c.query(`INSERT INTO rsvps (event_id, attendee_name, email, status) VALUES ($1, $2, $3, 'yes')`, [ev.id, 'U' + i, `u${i}@example.com`])
      .then(async () => { await new Promise(r => setTimeout(r, 50)); await c.query('COMMIT'); return 'ok'; })
      .catch(async e => { await c.query('ROLLBACK'); throw e; })));
  const { rows: [{ n }] } = await admin.query(`SELECT count(*)::int n FROM rsvps WHERE event_id=$1 AND status='yes'`, [ev.id]);
  const rejected = results.filter(r => r.status === 'rejected').map(r => r.reason.message.split(':')[0]);
  console.log(`${label}: capacity=${capacity}, concurrent clients=${clients}, accepted=${clients - rejected.length}, rejected=${rejected.length} [${[...new Set(rejected)].join(',')}], yes rows in DB=${n} -> ${n <= capacity ? 'PASS' : 'OVERBOOKED'}`);
  await Promise.all(conns.map(c => c.end())); await admin.end();
}
try {
  console.log('PostgreSQL', (await import('pg')).default ? 'embedded' : '', '- migrations:', files.join(', '));
  await run('BEFORE (original migration only)', files.slice(0, 1), 2, 10);
  await run('AFTER  (with enforce_rsvp_rules)', files, 2, 10);
  await run('AFTER  (with enforce_rsvp_rules)', files, 5, 25);
} finally { await server.stop(); }
