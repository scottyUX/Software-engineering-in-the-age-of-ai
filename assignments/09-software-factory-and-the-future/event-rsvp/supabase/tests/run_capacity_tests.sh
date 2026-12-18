#!/usr/bin/env bash
# Capacity tests against a throwaway local Postgres database (needs psql + a running
# server; creates the `anon` and `authenticated` roles if missing, like Supabase has).
#   ./supabase/tests/run_capacity_tests.sh          -> migrations incl. the fix
#   ./supabase/tests/run_capacity_tests.sh original -> Bolt's migration only
set -u
cd "$(dirname "$0")/.."
DB=rsvp_capacity_test
MODE=${1:-fixed}
psql -d postgres -qc "DROP DATABASE IF EXISTS $DB" -qc "CREATE DATABASE $DB" >/dev/null
psql -d postgres -qc "DO \$\$ BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='anon') THEN CREATE ROLE anon NOLOGIN; END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='authenticated') THEN CREATE ROLE authenticated NOLOGIN; END IF;
END \$\$" >/dev/null
q() { psql -d $DB -qAt -v ON_ERROR_STOP=1 "$@" 2>&1; }
for f in migrations/*.sql; do
  [[ $MODE == original && $f == *fix_capacity* ]] && continue
  q -f "$f" >/dev/null 2>&1 || { echo "migration failed: $f"; exit 1; }
done
q -c "GRANT USAGE ON SCHEMA public TO anon" >/dev/null

BIG=00000000-0000-0000-0000-00000000000a
SMALL=00000000-0000-0000-0000-00000000000b
ONE=00000000-0000-0000-0000-00000000000c
q -c "INSERT INTO events (id,title,starts_at,location,capacity) VALUES
  ('$BIG','Big conference',now(),'Hall A',100),
  ('$SMALL','Small dinner',now(),'Cafe',2),
  ('$ONE','One seat',now(),'Office',1)" >/dev/null
anon() { q -c "SET ROLE anon; $1"; }
rsvp() { anon "INSERT INTO rsvps (event_id,attendee_name,attendee_email,status) VALUES ('$1','$2','$3','$4')"; }

pass=0; fail=0
check() { if [[ $2 == *"$3"* ]]; then echo "PASS  $1"; pass=$((pass+1)); else echo "FAIL  $1 -> ${2:-<no error>}"; fail=$((fail+1)); fi; }
check_ok() { if [[ -z $2 ]]; then echo "PASS  $1"; pass=$((pass+1)); else echo "FAIL  $1 -> $2"; fail=$((fail+1)); fi; }

# 1. Yes RSVPs on one event must not count against another event.
rsvp $BIG A a@x.com yes >/dev/null; rsvp $BIG B b@x.com yes >/dev/null
check_ok "empty 2-seat event accepts its 1st yes while another event has 2 yes" "$(rsvp $SMALL C c@x.com yes)"
check_ok "... and its 2nd yes" "$(rsvp $SMALL D d@x.com yes)"
# 2. A full event rejects the next yes with a readable message.
check "3rd yes on the 2-seat event is rejected with 'Event full'" "$(rsvp $SMALL E e@x.com yes)" "Event full"
check_ok "a 'no' RSVP on a full event is still accepted" "$(rsvp $SMALL F f@x.com no)"
# 3. Emails are case-folded by the database, so the upsert key cannot be dodged.
check "same email in other case counts as the same attendee" \
  "$(rsvp $BIG A2 A@X.COM yes)" "duplicate key"
# 4. Capacity cannot be lowered below the current yes count.
check "lowering capacity below current yes count is rejected" \
  "$(anon "UPDATE events SET capacity = 1 WHERE id = '$SMALL'")" "Capacity below"
# 5. Two concurrent yes RSVPs for the last seat: exactly one may win.
( psql -d $DB -qAt -c "SET ROLE anon; BEGIN;
    INSERT INTO rsvps (event_id,attendee_name,attendee_email,status) VALUES ('$ONE','P','p@x.com','yes');
    SELECT pg_sleep(1.5); COMMIT;" >/dev/null 2>&1 ) &
sleep 0.5
rsvp $ONE Q q@x.com yes >/dev/null 2>&1
wait
yes_one=$(q -c "SELECT count(*) FROM rsvps WHERE event_id='$ONE' AND status='yes'")
check "concurrent yes RSVPs for a 1-seat event leave 1 yes (got $yes_one)" "$yes_one" "1"

echo "$pass passed, $fail failed ($MODE)"
psql -d postgres -qc "DROP DATABASE $DB" >/dev/null
[[ $fail -eq 0 ]]
