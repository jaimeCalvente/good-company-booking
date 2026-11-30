import { $, addDays, api, berlinTime, dateInBerlin, element, formatTime, showStatus } from './shared.js';
import { longDay } from './calendar.js';

const login = $('#trainer-login');
const diary = $('#diary');
const range = $('#range-form');
const block = $('#block-form');
const schedule = $('#schedule');
const status = $('#trainer-status');
const signout = $('#signout');
let token = '';
let loading = false;
let revision = 0;

const shortDay = new Intl.DateTimeFormat('en-GB', { day: 'numeric', month: 'short', timeZone: 'UTC' });
const short = day => shortDay.format(new Date(day + 'T00:00:00Z'));

function timeRange(item) {
  const sameDay = dateInBerlin(item.start) === dateInBerlin(item.end);
  return formatTime(item.start) + '–' + (sameDay ? formatTime(item.end) : short(dateInBerlin(item.end)) + ' ' + formatTime(item.end));
}

async function mutation(path, options, message) {
  if (loading) return false;
  loading = true;
  diary.setAttribute('inert', '');
  try {
    await api(path, { ...options, token });
    try {
      await refresh();
      showStatus(status, message, { focus: false });
    } catch {
      showStatus(status, message + ' The diary could not reload. Use Show these dates to try again.');
    }
    return true;
  } catch (error) {
    showStatus(status, error.message, { error: true });
    return false;
  } finally {
    diary.removeAttribute('inert');
    loading = false;
  }
}

function bookingEntry(item) {
  const cancelled = item.status === 'cancelled';
  const entry = element('li', '', 'entry' + (cancelled ? ' is-cancelled' : ''));
  const body = element('div', '', 'entry-body');
  const title = element('p', '', 'entry-title');
  title.append(element('strong', item.dog), ', ' + item.service_name);
  if (cancelled) title.append(element('span', 'Cancelled', 'entry-flag'));
  const contact = element('p', item.owner + ', ');
  const mail = element('a', item.email);
  mail.href = 'mailto:' + item.email;
  contact.append(mail, ', dog aged ' + item.age);
  const notes = [];
  const reminder = { pending: 'Reminder scheduled', sent: 'Reminder sent', cancelled: 'Reminder cancelled',
    failed: 'Reminder failed', unknown: 'Reminder not confirmed' }[item.reminder?.status];
  if (reminder) notes.push(reminder);
  if (item.google_calendar === 'synced') notes.push('In Google Calendar');
  if (item.google_calendar === 'pending') notes.push('Google Calendar update pending');
  body.append(title, contact, element('blockquote', item.goal));
  if (notes.length) body.append(element('p', notes.join('. ') + '.', 'entry-notes'));
  entry.append(element('p', timeRange(item), 'entry-time'), body);
  return entry;
}

function blockEntry(item) {
  const entry = element('li', '', 'entry is-block');
  const body = element('div', '', 'entry-body');
  const release = element('button', 'Release', 'text-button');
  release.type = 'button';
  release.addEventListener('click', () => mutation('/trainer/blocks/' + item.id, { method: 'DELETE' }, 'Time released.'));
  const title = element('p', '', 'entry-title');
  title.append(element('strong', 'Blocked'), ', ' + item.label);
  body.append(title, release);
  entry.append(element('p', timeRange(item), 'entry-time'), body);
  return entry;
}

async function refresh() {
  const current = ++revision;
  const params = new URLSearchParams(new FormData(range));
  const data = await api('/trainer/schedule?' + params, { token });
  if (current !== revision) return;
  const items = [...data.bookings.map(item => ({ item, block: false })), ...data.blocks.map(item => ({ item, block: true }))]
    .sort((left, right) => left.item.start.localeCompare(right.item.start));
  const groups = new Map();
  for (const row of items) {
    const day = dateInBerlin(row.item.start);
    if (!groups.has(day)) groups.set(day, []);
    groups.get(day).push(row);
  }
  const { first, last } = range.elements;
  $('#range-title').textContent = short(first.value) + ' to ' + short(last.value);
  const sessions = data.bookings.filter(item => item.status !== 'cancelled').length;
  $('#range-count').textContent = sessions === 1 ? '1 session' : sessions + ' sessions';
  schedule.replaceChildren(...[...groups].map(([day, rows]) => {
    const section = element('section', '', 'day');
    const list = element('ol', '', 'entries');
    list.append(...rows.map(row => row.block ? blockEntry(row.item) : bookingEntry(row.item)));
    section.append(element('h2', longDay(day), 'day-title'), list);
    return section;
  }));
  if (!items.length) schedule.append(element('p', 'Nothing booked or blocked on these dates.', 'empty'));
}

login.addEventListener('submit', async event => {
  event.preventDefault();
  const submit = $('button', login);
  submit.disabled = true;
  token = login.elements.key.value;
  try {
    const { today, last_date: maxDay } = await api('/catalog');
    range.elements.first.value = today;
    range.elements.last.value = addDays(today, 7);
    for (const field of [range.elements.first, range.elements.last]) {
      field.min = addDays(today, -90);
      field.max = maxDay;
    }
    await refresh();
    login.reset();
    $('#login').hidden = true;
    diary.hidden = false;
    signout.hidden = false;
    status.hidden = true;
  } catch (error) {
    token = '';
    showStatus(status, error.message, { error: true });
  } finally {
    submit.disabled = false;
  }
});

range.addEventListener('submit', async event => {
  event.preventDefault();
  try {
    await refresh();
    status.hidden = true;
  } catch (error) {
    showStatus(status, error.message, { error: true });
  }
});

block.addEventListener('submit', async event => {
  event.preventDefault();
  try {
    const body = { label: block.elements.label.value,
      start: berlinTime(block.elements.start.value), end: berlinTime(block.elements.end.value) };
    if (await mutation('/trainer/blocks', { body }, 'Time blocked.')) block.reset();
  } catch (error) {
    showStatus(status, error.message, { error: true });
  }
});

signout.addEventListener('click', () => {
  revision++;
  token = '';
  diary.hidden = true;
  signout.hidden = true;
  $('#login').hidden = false;
  status.hidden = true;
  schedule.replaceChildren();
  login.elements.key.focus();
});
