# Gatherly — Event RSVP App

A small event RSVP app: create and manage events, and let visitors RSVP "yes" or "no" with their name and email. Capacity is enforced — once an event is full, new "yes" RSVPs are blocked with an "Event full" message.

Built with an Express backend and JSON file persistence (no external database needed), plus a React + Vite frontend.

## Features

- Create, view, edit, and delete events (title, description, date/time, location, capacity)
- RSVP "yes" or "no" with name and email on each event page
- One RSVP per email per event — submitting again updates your response
- Capacity enforcement: "yes" RSVPs are blocked once the event is full ("Event full")
- Live "yes" count vs. capacity shown on every event card and event page
- Validation with friendly error messages (required fields, valid email, capacity ≥ 1)
- Search events by title or location

## Prerequisites

- [Node.js](https://nodejs.org/) 18 or newer (includes npm)

## Install

```bash
npm install
```

## Run (development)

Starts the API server (port 3001) and the Vite dev server (port 5173) together:

```bash
npm run dev
```

Then open http://localhost:5173 in your browser.

You can also run them separately:

```bash
npm run dev:server   # API only, on http://localhost:3001
npm run dev:client   # frontend only, on http://localhost:5173
```

## Production

Build the frontend and serve it from the Express server:

```bash
npm run build
npm start            # serves the app on http://localhost:3001
```

## Environment variables (all optional)

| Variable    | Default                  | Purpose                                            |
| ----------- | ------------------------ | -------------------------------------------------- |
| `PORT`      | `3001`                   | Port the API/server listens on                     |
| `DATA_FILE` | `server/data/db.json`    | Path to the JSON file used for persistence         |
| `NODE_ENV`  | –                        | Set to `production` to serve the built frontend    |

Example:

```bash
PORT=4000 DATA_FILE=/tmp/my-events.json npm run dev:server
```

## Data

All events and RSVPs are stored in a single JSON file (by default `server/data/db.json`). It is created automatically on first run and persists across restarts. Delete the file to reset the app to empty.

## API overview

| Method   | Path                    | Description                                   |
| -------- | ----------------------- | --------------------------------------------- |
| `GET`    | `/api/events`           | List events with yes/no counts                |
| `POST`   | `/api/events`           | Create an event                               |
| `GET`    | `/api/events/:id`       | Event detail with its RSVPs                   |
| `PUT`    | `/api/events/:id`       | Update an event                               |
| `DELETE` | `/api/events/:id`       | Delete an event (and its RSVPs)               |
| `POST`   | `/api/events/:id/rsvps` | RSVP yes/no; returns 409 "Event full" if full |

Validation errors return `400` with `{ "errors": { field: message } }`; capacity-blocked RSVPs return `409` with `{ "error": "Event full" }`.

## Project structure

```
server/
  index.cjs      Express app + API routes
  db.cjs         JSON file persistence (atomic writes)
  validate.cjs   Request validation
  data/db.json   Data file (auto-created)
src/
  pages/         Events list, event detail, create event
  components/    Event card, event form, delete confirmation
  lib/api.ts     API client and types
```
