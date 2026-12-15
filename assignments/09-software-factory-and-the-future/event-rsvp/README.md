# EventRSVP

A small event management and RSVP application generated using
Bolt.new and subsequently evaluated and corrected manually
for Week 9 of AI-Augmented Software Engineering.

## Features

- Create, view, edit and delete events.
- Configure event title, description, date, location and capacity.
- Submit Yes or No RSVPs using a name and email.
- Update an existing RSVP using the same email address.
- Display confirmed attendance and remaining capacity.
- Prevent overbooking and invalid capacity reductions.
- Persist events and RSVPs in PostgreSQL.
- Display validation, capacity and configuration errors.

## Technology stack

- React 18
- TypeScript
- Vite
- Tailwind CSS
- Supabase / PostgreSQL
- React Router
- Lucide React

## Prerequisites

- Node.js 20.19+ or 22.12+ (tested with Node.js 24.19.0)
- npm (tested with npm 11.17.0)
- A Supabase project
- Internet access for the hosted database

## Local setup

### 1. Install dependencies

From the event-rsvp directory:

    npm ci

### 2. Configure the database

Create a Supabase project.

Open its SQL Editor and execute the following migration files
in order:

1. supabase/migrations/20261208120251_create_events_and_rsvps.sql
2. supabase/migrations/20261208140000_fix_capacity_integrity.sql

The first migration creates the original Bolt-generated schema.
The second adds the manually implemented integrity corrections.

### 3. Configure environment variables

Copy the environment template:

    cp .env.example .env

On Windows PowerShell, use:

    Copy-Item .env.example .env

Populate the following variables using your Supabase project URL
and public publishable or legacy anon key:

    VITE_SUPABASE_URL=
    VITE_SUPABASE_ANON_KEY=

Do not use a service-role key, secret key or database password.

The .env file is excluded from version control. Configuration
must be supplied separately for each local installation.

### 4. Start the application

    npm run dev

Open the URL printed by Vite, normally:

http://localhost:5173

Restart Vite after changing environment variables.

## Verification

Run the static checks and production build:

    npm run typecheck
    npm run lint
    npm run build

### Database regression tests

Execute tests/capacity_regression.sql in the Supabase SQL Editor
after applying both migrations.

The suite checks nine database behaviors, including overbooking,
capacity reduction, RSVP updates and cascade deletion.

Temporary test data is rolled back.

### Concurrent RSVP tests

With a configured .env file:

    node --env-file=.env tests/concurrency.mjs

The test performs ten rounds with five competing RSVP requests
per event. Each event has a capacity of one.

Exactly one request must succeed in each round, four must be
rejected, and the persisted confirmed attendance must equal one.

Temporary test events are deleted after each round.

Run these tests against a dedicated development database.

## Security and limitations

This is an educational prototype without authentication.

The original database policies permit anonymous CRUD operations
and access to attendee information. Row-level security is enabled,
but its permissive policies do not provide user isolation.

Use synthetic data only. Do not deploy this application publicly
with real attendee information.

A production implementation would require authentication,
authorization, private attendee information and abuse prevention.

Concurrency testing covers the tested request patterns under
normal database transaction behavior. It is not a formal proof
of correctness under every possible transaction schedule.

ESLint completes without errors but reports a compatibility
warning between TypeScript 5.6.3 and the installed parser.

## Evaluation

See ../writeup.md for the generation process, identified defects,
manual corrections, testing results and reflection.
