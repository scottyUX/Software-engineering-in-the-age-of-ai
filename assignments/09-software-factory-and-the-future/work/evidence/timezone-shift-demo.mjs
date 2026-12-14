// Reproduces EventForm's round-trip: datetime-local value -> toISOString() (save) -> edit form initial value
const typed = '2026-12-05T19:00';                       // user picks 19:00 local
let stored = new Date(typed).toISOString();             // createEvent: starts_at
console.log('created  :', typed, '->', stored);
for (let i = 1; i <= 2; i++) {
  const shown = new Date(stored).toISOString().slice(0, 16); // EventForm initial value (BUG: UTC)
  stored = new Date(shown).toISOString();                    // save edit without touching the date
  console.log(`edit #${i}  : form shows ${shown} -> saved ${stored}`);
}
const pad = n => String(n).padStart(2, '0');
const toLocalInput = iso => { const d = new Date(iso); return `${d.getFullYear()}-${pad(d.getMonth()+1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`; };
let s2 = new Date(typed).toISOString();
console.log('fixed    : form shows', toLocalInput(s2), '-> saved', new Date(toLocalInput(s2)).toISOString());
