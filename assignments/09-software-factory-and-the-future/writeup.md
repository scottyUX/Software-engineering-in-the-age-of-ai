# Week 9 - The Software Factory: Generate & Critique

## Project: EventRSVP

## 1. Generation process

The application was generated using Bolt.new with the supplied
Event RSVP starter prompt.

The generated stack consisted of React, TypeScript, Vite,
Tailwind CSS and Supabase.

One application was generated. A second prompt attempted to
correct the missing database configuration.

- Initial generation prompts: 1
- Corrective prompts: 1
- Total submitted prompts: 2
- Generated application versions evaluated: 1

The original exported application was preserved in Git commit
a84c72f before manual source corrections.

### Initial prompt

Build a small **Event RSVP** web app.

**Entities**

- Event: title, description, date/time, location, capacity
  (integer).
- RSVP: attendee name, email, status (yes / no), linked to
  an event.

**Features**

- Create, view, edit, and delete events (CRUD).
- On an event page, a visitor can RSVP yes or no with their
  name and email.
- Enforce capacity: block new yes RSVPs once the event is full;
  show "Event full".
- Show a live count of yes RSVPs vs. capacity on each event.
- Basic validation (required fields, valid email) and friendly
  error messages.

**Tech**

- Any modern full-stack default the generator prefers.
- Persistent storage (a database or file store).
- A clean, simple UI that surfaces: list of events, event
  detail + RSVP form, and a "create event" form.

**Deliverable**

- A running app with clear instructions to run it locally.

### Corrective prompt

The generated application has a blank preview. The browser
console reports:

Uncaught Error: Missing Supabase configuration. Make sure
VITE_SUPABASE_URL and VITE_SUPABASE_ANON_KEY are set.

The database panel also indicates that no Bolt Database has
been provisioned, despite your previous completion report.

Please fix the existing application without regenerating or
redesigning it.

1. Provision and connect the Bolt Database.
2. Apply the existing events and RSVPs SQL migration.
3. Configure the required environment variables.
4. Verify that the preview renders successfully.
5. Verify that events and RSVPs can be created and persisted.
6. Provide accurate instructions for connecting the exported
   application to the database locally.

Preserve the existing UI, technology stack and application
functionality. Report exactly what was changed.

## 2. Evaluation and corrections

### DEF-01: Missing database configuration

Bolt initially reported that the application was complete,
but the preview was blank and the exported application
could not initialize its Supabase client.

The original src/lib/supabase.ts throws an exception when
the required environment variables are missing.

Bolt subsequently reported that it had restored the .env
file. However, independent terminal inspection still
reported that the file did not exist in the project directory.

The database panel also displayed a setup prompt. This was
an observation of the interface, not conclusive evidence
that the underlying database did not exist.

Correction method: corrective prompting followed by manual
configuration and source changes.

An independent Supabase development project was created,
the original migration was applied, and the local application
was configured using the project's public connection settings.

A safe .env.example template and accurate setup instructions
were added. The application entry point was modified to
display a readable recovery message instead of a blank screen.

Verification: the configured application rendered successfully,
and removing its configuration after the correction displayed
the intended startup error.

Evidence 03-2 records a controlled reproduction of the original
configuration exception. Evidence 03-1 shows a separate
development-server availability problem and is not counted
as an application defect.

### DEF-02: Invalid capacity reduction

The original database migration checks capacity when accepting
Yes RSVPs, but it does not validate capacity changes on events.

A test event with capacity two was created. Alice and Bob
both confirmed attendance. Editing the capacity to one
succeeded, producing an invalid attendance count of 2/1.

Correction method: manual SQL migration and frontend error
handling.

A database trigger now rejects capacity reductions below
the number of confirmed attendees. The frontend also maps
the database exception to a meaningful validation message.

Verification: the invalid reduction was rejected after
applying the corrective migration. Valid capacity changes
continued to work. The automated database regression suite
also verified the corrected behavior.

### DEF-03: Concurrent RSVP integrity risk

The generated migration and README claimed that capacity
would be enforced even during concurrent requests.

Source inspection showed that the original trigger counted
confirmed RSVPs without locking the associated event row.
Competing transactions could therefore observe the same
available capacity.

Correction method: manual SQL migration.

The corrected trigger acquires an event row lock before
checking confirmed attendance. It also covers changes to
the associated event ID.

Verification: ten rounds of five competing RSVP requests
were executed through the public Supabase API. All ten
rounds passed, with one accepted response, four rejected
responses and one persisted confirmed attendee per event.

The original race condition was identified by source
inspection, not experimentally reproduced. The successful
corrected tests provide practical evidence rather than a
formal concurrency guarantee.

### DEF-04: Stale RSVP feedback

The original RSVP form retained its success message when
the visitor changed the attendee details.

Evidence 07 shows an Event full warning alongside an earlier
success message, despite the newly entered attendee not
appearing in the guest list.

Correction method: manual frontend changes.

Success and server-error messages are now cleared when
attendee details or RSVP choices change. Form controls
are disabled during submission, and existing No responses
cannot bypass the frontend capacity restriction.

The source changes passed TypeScript, build and lint checks.
Final post-patch UI verification passed: changing attendee
details cleared previous success feedback, and an existing
No RSVP could not be submitted as Yes while the event was full.

### Additional code quality correction

The original ESLint run reported two explicit-any errors
in src/lib/data.ts.

The affected expressions were replaced with explicit
Event and Rsvp types. ESLint subsequently completed with
zero errors.

## 3. Verification results

| Check | Result |
| --- | --- |
| Local application rendering | PASS |
| Manual database capacity correction | PASS |
| Database regression suite | 9/9 PASS |
| Concurrent RSVP test rounds | 10/10 PASS |
| Competing RSVP requests | 50 tested |
| TypeScript check | PASS |
| Production build | PASS |
| ESLint | PASS - zero errors |
| Git whitespace check | PASS |
| Environment file exclusion | PASS |
| Missing-configuration fallback | PASS |
| Final post-patch frontend verification | 3/3 PASS |

The sequential SQL suite was executed in the SQL Editor.
The concurrency suite used the application's public API
access path.

The earlier manual checklist was completed before the
final frontend patch was independently confirmed. It is
therefore not presented as final post-patch UI verification.

A separate final frontend retest confirmed all three checks:

- Invalid capacity reduction displays the specific validation error.
- An existing No RSVP cannot be submitted as Yes when full.
- Changing attendee details clears previous success feedback.

## 4. Remaining limitations

The generated application uses intentionally permissive
anonymous database policies. It does not provide authentication,
ownership checks or attendee privacy.

The prototype was tested using synthetic data only.
Authentication and authorization would be required before
production deployment.

The TypeScript ESLint parser also reports a compatibility
warning, although lint completes without errors.

## 5. Reflection

Generating the initial application with Bolt was faster than
building the same interface and database structure manually.
However, its completion reports did not reliably establish
that the exported application was configured correctly or
that every database invariant was enforced. Manual evaluation
and regression testing were necessary to distinguish working
features from unsupported claims. In a self-improving software
factory with minimal human input, verification would likely
break first because an agent could repeatedly accept its own
incorrect assumptions. I would require independent automated
acceptance tests, database integrity checks and a human
approval gate before deployment.

## 6. Evidence

See [Evidence Index](evidence/README.md) for all 14 screenshots
and [SHA256 checksums](evidence/SHA256SUMS.txt) for integrity verification.

The evidence directory contains screenshots documenting
the generation process, original failures, corrective work
and regression tests.

The original generated source remains available in the
baseline Git commit for comparison with the corrected code.
