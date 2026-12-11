const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

function validateEvent(body) {
  const errors = {};
  const title = typeof body.title === 'string' ? body.title.trim() : '';
  const description =
    typeof body.description === 'string' ? body.description.trim() : '';
  const dateTime = typeof body.dateTime === 'string' ? body.dateTime.trim() : '';
  const location = typeof body.location === 'string' ? body.location.trim() : '';
  const capacity = Number(body.capacity);

  if (!title) errors.title = 'Title is required.';
  else if (title.length > 120) errors.title = 'Title must be 120 characters or fewer.';

  if (!dateTime) errors.dateTime = 'Date and time are required.';
  else {
    const d = new Date(dateTime);
    if (isNaN(d.getTime())) errors.dateTime = 'Enter a valid date and time.';
    else if (d.getTime() <= Date.now()) errors.dateTime = 'Event date and time must be in the future.';
  }

  if (!location) errors.location = 'Location is required.';
  else if (location.length > 200) errors.location = 'Location must be 200 characters or fewer.';

  if (body.capacity === undefined || body.capacity === null || body.capacity === '') {
    errors.capacity = 'Capacity is required.';
  } else if (!Number.isInteger(capacity) || capacity < 1) {
    errors.capacity = 'Capacity must be a whole number of at least 1.';
  } else if (capacity > 100000) {
    errors.capacity = 'Capacity must be 100,000 or less.';
  }

  if (description.length > 2000) errors.description = 'Description must be 2000 characters or fewer.';

  return {
    errors,
    value: { title, description, dateTime, location, capacity },
  };
}

function validateRsvp(body) {
  const errors = {};
  const name = typeof body.name === 'string' ? body.name.trim() : '';
  const email = typeof body.email === 'string' ? body.email.trim() : '';
  const status = body.status;

  if (!name) errors.name = 'Name is required.';
  else if (name.length > 100) errors.name = 'Name must be 100 characters or fewer.';

  if (!email) errors.email = 'Email is required.';
  else if (!EMAIL_RE.test(email) || email.length > 254) errors.email = 'Enter a valid email address.';

  if (status !== 'yes' && status !== 'no') errors.status = 'Status must be "yes" or "no".';

  return { errors, value: { name, email, status } };
}

module.exports = { validateEvent, validateRsvp };
