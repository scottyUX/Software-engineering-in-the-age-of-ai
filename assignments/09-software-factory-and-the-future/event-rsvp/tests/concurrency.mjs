import { createClient } from '@supabase/supabase-js';
import assert from 'node:assert/strict';

const url = process.env.VITE_SUPABASE_URL;
const key = process.env.VITE_SUPABASE_ANON_KEY;

assert.ok(url && key, 'Missing Supabase configuration');

const db = createClient(url, key);
const rounds = 10;

let passed = 0;

for (let round = 1; round <= rounds; round++) {
  const { data: event, error } = await db
    .from('events')
    .insert({
      title: `Concurrency test ${round}`,
      description: 'Temporary automated test',
      starts_at: new Date(Date.now() + 86400000).toISOString(),
      location: 'Test location',
      capacity: 1
    })
    .select()
    .single();

  if (error) throw new Error(error.message);

  try {
    const results = await Promise.all(
      Array.from({ length: 5 }, (_, i) =>
        db.from('rsvps').insert({
          event_id: event.id,
          attendee_name: `Test attendee ${i}`,
          attendee_email: `test${i}@example.com`,
          status: 'yes'
        })
      )
    );

    const accepted = results.filter(r => !r.error).length;
    const rejected = results.filter(
      r => r.error?.message.includes('Event full')
    ).length;

    const { count, error: countError } = await db
      .from('rsvps')
      .select('*', { count: 'exact', head: true })
      .eq('event_id', event.id)
      .eq('status', 'yes');

    if (countError) throw new Error(countError.message);

    assert.equal(accepted, 1);
    assert.equal(rejected, 4);
    assert.equal(count, 1);

    passed++;

    console.log(
      `PASS Round ${round}: accepted=${accepted}, rejected=${rejected}, persisted=${count}`
    );
  } finally {
    const { error: cleanupError } = await db
      .from('events')
      .delete()
      .eq('id', event.id);

    if (cleanupError) {
      throw new Error(`Cleanup failed: ${cleanupError.message}`);
    }
  }
}

console.log(`ALL ${passed}/${rounds} CONCURRENCY ROUNDS PASSED`);
