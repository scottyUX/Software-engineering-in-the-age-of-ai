const express = require('express');
const path = require('path');
const { read, persist, DATA_FILE } = require('./db.cjs');
const { validateEvent, validateRsvp } = require('./validate.cjs');

const app = express();
app.use(express.json());

function eventWithCounts(event) {
  const data = read();
  const yesCount = data.rsvps.filter((r) => r.eventId === event.id && r.status === 'yes').length;
  const noCount = data.rsvps.filter((r) => r.eventId === event.id && r.status === 'no').length;
  return { ...event, yesCount, noCount, isFull: yesCount >= event.capacity };
}

function findEvent(id) {
  return read().events.find((e) => e.id === id);
}

function listEvents(req, res) {
  const data = read();
  const events = data.events
    .slice()
    .sort((a, b) => new Date(a.dateTime) - new Date(b.dateTime))
    .map(eventWithCounts);
  res.json({ events });
}

function getEvent(req, res) {
  const event = findEvent(Number(req.params.id));
  if (!event) return res.status(404).json({ error: 'Event not found.' });
  const rsvps = read()
    .rsvps.filter((r) => r.eventId === event.id)
    .sort((a, b) => new Date(b.createdAt) - new Date(a.createdAt));
  res.json({ event: eventWithCounts(event), rsvps });
}

function createEvent(req, res) {
  const { errors, value } = validateEvent(req.body || {});
  if (Object.keys(errors).length) return res.status(400).json({ errors });
  const data = read();
  const event = { id: data.nextEventId++, ...value, createdAt: new Date().toISOString() };
  data.events.push(event);
  persist();
  res.status(201).json({ event: eventWithCounts(event) });
}

function updateEvent(req, res) {
  const event = findEvent(Number(req.params.id));
  if (!event) return res.status(404).json({ error: 'Event not found.' });
  const { errors, value } = validateEvent(req.body || {});
  if (Object.keys(errors).length) return res.status(400).json({ errors });
  const data = read();
  const yesCount = data.rsvps.filter((r) => r.eventId === event.id && r.status === 'yes').length;
  if (value.capacity < yesCount) {
    return res.status(400).json({
      errors: {
        capacity: `Capacity cannot be lower than the ${yesCount} current "yes" RSVPs.`,
      },
    });
  }
  Object.assign(event, value);
  persist();
  res.json({ event: eventWithCounts(event) });
}

function deleteEvent(req, res) {
  const event = findEvent(Number(req.params.id));
  if (!event) return res.status(404).json({ error: 'Event not found.' });
  const data = read();
  data.events = data.events.filter((e) => e.id !== event.id);
  data.rsvps = data.rsvps.filter((r) => r.eventId !== event.id);
  persist();
  res.json({ ok: true });
}

function createRsvp(req, res) {
  const event = findEvent(Number(req.params.id));
  if (!event) return res.status(404).json({ error: 'Event not found.' });
  if (new Date(event.dateTime).getTime() <= Date.now()) {
    return res.status(400).json({ error: 'Cannot RSVP to an event that has already passed.' });
  }
  const { errors, value } = validateRsvp(req.body || {});
  if (Object.keys(errors).length) return res.status(400).json({ errors });

  const data = read();
  const existing = data.rsvps.find(
    (r) => r.eventId === event.id && r.email.toLowerCase() === value.email.toLowerCase()
  );

  if (value.status === 'yes') {
    const yesCount = data.rsvps.filter((r) => r.eventId === event.id && r.status === 'yes').length;
    const alreadyYes = existing && existing.status === 'yes';
    if (!alreadyYes && yesCount >= event.capacity) {
      return res.status(409).json({ error: 'Event full' });
    }
  }

  let rsvp;
  if (existing) {
    existing.name = value.name;
    existing.status = value.status;
    existing.updatedAt = new Date().toISOString();
    rsvp = existing;
  } else {
    rsvp = {
      id: data.nextRsvpId++,
      eventId: event.id,
      ...value,
      createdAt: new Date().toISOString(),
    };
    data.rsvps.push(rsvp);
  }
  persist();
  res.status(existing ? 200 : 201).json({ rsvp, event: eventWithCounts(event) });
}

function deleteRsvp(req, res) {
  const event = findEvent(Number(req.params.id));
  if (!event) return res.status(404).json({ error: 'Event not found.' });
  const rsvpId = Number(req.params.rsvpId);
  const data = read();
  const index = data.rsvps.findIndex((r) => r.eventId === event.id && r.id === rsvpId);
  if (index === -1) return res.status(404).json({ error: 'RSVP not found.' });
  data.rsvps.splice(index, 1);
  persist();
  res.json({ ok: true, event: eventWithCounts(event) });
}

const api = express.Router();
api.get('/events', listEvents);
api.post('/events', createEvent);
api.get('/events/:id', getEvent);
api.put('/events/:id', updateEvent);
api.delete('/events/:id', deleteEvent);
api.post('/events/:id/rsvps', createRsvp);
api.delete('/events/:id/rsvps/:rsvpId', deleteRsvp);
app.use('/api', api);

app.use('/api', (req, res) => res.status(404).json({ error: 'Not found.' }));

if (process.env.NODE_ENV === 'production') {
  const dist = path.join(__dirname, '..', 'dist');
  app.use(express.static(dist));
  app.get('*', (req, res) => res.sendFile(path.join(dist, 'index.html')));
}

const PORT = process.env.PORT || 3001;
app.listen(PORT, () => {
  console.log(`API server listening on http://localhost:${PORT}`);
  console.log(`Data file: ${DATA_FILE}`);
});
