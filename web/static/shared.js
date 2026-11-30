const zone = 'Europe/Berlin';
const dateFormat = new Intl.DateTimeFormat('en-GB', { timeZone: zone, dateStyle: 'full', timeStyle: 'short' });
const timeFormat = new Intl.DateTimeFormat('en-GB', { timeZone: zone, hour: '2-digit', minute: '2-digit' });
const localFormat = new Intl.DateTimeFormat('sv-SE', {
  timeZone: zone, year: 'numeric', month: '2-digit', day: '2-digit',
  hour: '2-digit', minute: '2-digit', hourCycle: 'h23',
});
const euroFormat = new Intl.NumberFormat('en-IE', { style: 'currency', currency: 'EUR', maximumFractionDigits: 2 });

export const $ = (selector, parent = document) => parent.querySelector(selector);
export const formatTime = value => timeFormat.format(new Date(value));
export const formatAppointment = value => dateFormat.format(new Date(value));
export const formatPrice = amount => euroFormat.format(amount / 100);
export const dateInBerlin = value => localFormat.format(new Date(value)).slice(0, 10);

export function addDays(day, count) {
  const date = new Date(day + 'T00:00:00Z');
  date.setUTCDate(date.getUTCDate() + count);
  return date.toISOString().slice(0, 10);
}

export function berlinTime(value) {
  const asLocal = epoch => localFormat.format(new Date(epoch)).replace(' ', 'T');
  const utc = Date.parse(value + ':00Z');
  const matches = [utc - 3600000, utc - 7200000].filter(epoch => asLocal(epoch) === value);
  if (matches.length !== 1) throw new Error('Choose a Berlin time outside the clock change.');
  return new Date(matches[0]).toISOString();
}

export async function api(path, { body, method = body === undefined ? 'GET' : 'POST', token = '' } = {}) {
  const headers = { Accept: 'application/json' };
  if (body !== undefined) headers['Content-Type'] = 'application/json';
  if (token) headers.Authorization = 'Bearer ' + token;
  const response = await fetch('/api/training' + path, {
    method, headers, body: body === undefined ? undefined : JSON.stringify(body), cache: 'no-store',
  }).catch(() => { throw new Error('Could not reach Good Company. Try again.'); });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = new Error(data.detail || 'Something went wrong. Try again.');
    error.status = response.status;
    throw error;
  }
  return data;
}

export function element(tag, content, className) {
  const node = document.createElement(tag);
  if (content) node.textContent = content;
  if (className) node.className = className;
  return node;
}

export function link(path, label, className) {
  const node = element('a', label, className);
  node.href = path;
  return node;
}

export function showStatus(node, message, { error = false, focus = true } = {}) {
  node.className = 'form-status' + (error ? ' error' : '');
  node.replaceChildren(message);
  node.hidden = false;
  if (focus) node.focus();
}

export function bookingKey(value) {
  return value.trim().split('#').at(-1).match(/^([0-9a-f]{24})\.([A-Za-z0-9_-]{43})$/);
}

export function bookingToken() {
  return btoa(String.fromCharCode(...crypto.getRandomValues(new Uint8Array(32))))
    .replaceAll('+', '-').replaceAll('/', '_').replaceAll('=', '');
}

export function makeSlots({ date, select, status, load, exclude = () => '' }) {
  let generation = 0;
  return async function refresh({ findNext = false } = {}) {
    const id = ++generation;
    const chosen = select.value;
    if (!date.value || !date.checkValidity()) {
      select.replaceChildren(new Option('Choose an available date', ''));
      select.disabled = false;
      status.textContent = '';
      return;
    }
    const first = date.value;
    const last = findNext ? [addDays(first, 7), date.max].sort()[0] : first;
    select.replaceChildren(new Option('Checking availability…', ''));
    status.textContent = 'Checking availability…';
    select.disabled = true;
    try {
      const { days } = await load(first, last);
      if (id !== generation) return;
      const available = Object.entries(days).map(([day, slots]) =>
        [day, slots.filter(slot => slot !== exclude())]);
      const [day, slots] = available.find(([, times]) => times.length > 0) || [first, []];
      date.value = day;
      select.replaceChildren(new Option(slots.length ? 'Choose a time' : 'No times available', ''),
        ...slots.map(slot => new Option(formatTime(slot), slot)));
      if (slots.includes(chosen)) select.value = chosen;
      status.textContent = slots.length ? 'Times in Berlin time.' : 'No times on this date. Try a different day.';
    } catch (error) {
      if (id !== generation) return;
      select.replaceChildren(new Option('Availability unavailable', ''));
      status.textContent = error.message;
    } finally {
      if (id === generation) select.disabled = false;
    }
  };
}
