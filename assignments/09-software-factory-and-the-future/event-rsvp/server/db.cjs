const fs = require('fs');
const path = require('path');

const DATA_FILE = process.env.DATA_FILE
  ? path.resolve(process.env.DATA_FILE)
  : path.join(__dirname, 'data', 'db.json');

let data = null;
let writeQueue = Promise.resolve();

function emptyData() {
  return { events: [], rsvps: [], nextEventId: 1, nextRsvpId: 1 };
}

function load() {
  if (data) return;
  try {
    const raw = fs.readFileSync(DATA_FILE, 'utf8');
    const parsed = JSON.parse(raw);
    data = {
      events: Array.isArray(parsed.events) ? parsed.events : [],
      rsvps: Array.isArray(parsed.rsvps) ? parsed.rsvps : [],
      nextEventId: Number.isInteger(parsed.nextEventId) ? parsed.nextEventId : 1,
      nextRsvpId: Number.isInteger(parsed.nextRsvpId) ? parsed.nextRsvpId : 1,
    };
  } catch {
    data = emptyData();
    persist();
  }
}

function persist() {
  writeQueue = writeQueue.then(() => {
    try {
      fs.mkdirSync(path.dirname(DATA_FILE), { recursive: true });
      const tmp = DATA_FILE + '.tmp';
      fs.writeFileSync(tmp, JSON.stringify(data, null, 2), 'utf8');
      fs.renameSync(tmp, DATA_FILE);
    } catch (err) {
      console.error('Failed to persist data:', err.message);
    }
  });
  return writeQueue;
}

function read() {
  load();
  return data;
}

module.exports = { read, persist, DATA_FILE };
