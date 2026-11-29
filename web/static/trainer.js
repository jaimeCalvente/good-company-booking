import { $, addDays, api, berlinTime, dateInBerlin, element, formatAppointment, formatTime, showStatus } from './shared.js';

const login = $('#trainer-login');
const tools = $('#trainer-tools');
const range = $('#range-form');
const block = $('#block-form');
const schedule = $('#schedule');
const status = $('#trainer-status');
let token = '';
let loading = false;
let scheduleRevision = 0;

function button(label, action) {
  const node = element('button', label, 'button button-secondary');
  node.type = 'button';
  node.addEventListener('click', action);
  return node;
}

async function mutation(path, options, message) {
  if (loading) return;
  loading = true;
  tools.setAttribute('inert', '');
  schedule.setAttribute('inert', '');
  try {
    await api(path, { ...options, token });
    try {
      await refresh();
      showStatus(status, message);
    } catch {
      showStatus(status, message + ' The diary could not refresh. Use Refresh schedule to try again.');
    }
    return true;
  } catch (error) {
    showStatus(status, error.message, { error: true });
    return false;
  } finally {
    tools.removeAttribute('inert');
    schedule.removeAttribute('inert');
    loading = false;
  }
}

function diaryEntry(item, isBlock) {
  const entry = element('article', '', 'diary-entry');
  const end = dateInBerlin(item.start) === dateInBerlin(item.end) ? formatTime(item.end) : formatAppointment(item.end);
  const time = formatAppointment(item.start) + '–' + end;
  entry.append(element('p', time + ' Berlin time', 'eyebrow'));
  if (isBlock) {
    entry.append(element('h4', item.label), element('p', 'Blocked time'),
      button('Release time', () => mutation('/trainer/blocks/' + item.id, { method: 'DELETE' }, 'Time released.')));
    return entry;
  }
  const state = item.status === 'cancelled' ? 'Cancelled' : 'Confirmed';
  entry.append(element('h4', item.service_name + ' · ' + item.dog + ' · ' + state));
  entry.append(element('p', item.owner + ' · ' + item.email + ' · Dog’s age: ' + item.age), element('p', item.goal));
  if (item.google_calendar === 'pending') entry.append(element('p', 'Google Calendar sync pending'));
  if (item.google_calendar === 'synced') entry.append(element('p', 'Google Calendar synced'));
  const reminderText = { pending: 'scheduled', sent: 'sent', cancelled: 'cancelled',
    failed: 'delivery failed', unknown: 'delivery unverified' }[item.reminder?.status];
  if (reminderText) entry.append(element('p', 'Email reminder ' + reminderText));
  return entry;
}

async function refresh() {
  const current = ++scheduleRevision;
  const params = new URLSearchParams(new FormData(range));
  const data = await api('/trainer/schedule?' + params, { token });
  if (current !== scheduleRevision) return;
  const items = [...data.bookings.map(item => ({ item, block: false })), ...data.blocks.map(item => ({ item, block: true }))]
    .sort((left, right) => left.item.start.localeCompare(right.item.start));
  schedule.replaceChildren(...items.map(row => diaryEntry(row.item, row.block)));
  if (!items.length) schedule.append(element('p', 'No bookings or blocked time in this range.'));
}

login.addEventListener('submit', async event => {
  event.preventDefault();
  const submit = $('button', login);
  submit.disabled = true;
  token = login.elements.key.value;
  try {
    const { today, last_date: maxDay } = await api('/catalog');
    range.elements.first.value = addDays(today, -3);
    range.elements.last.value = addDays(today, 7);
    for (const field of [range.elements.first, range.elements.last]) {
      field.min = addDays(today, -90);
      field.max = maxDay;
    }
    await refresh();
    login.reset();
    login.hidden = true;
    tools.hidden = false;
    status.hidden = true;
    range.elements.first.focus();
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
    if (await mutation('/trainer/blocks', { body }, 'Time blocked. Check the schedule dates to see it.')) block.reset();
  } catch (error) {
    showStatus(status, error.message, { error: true });
  }
});

$('#signout').onclick = () => {
  scheduleRevision++;
  token = '';
  tools.hidden = true;
  login.hidden = false;
  status.hidden = true;
  schedule.replaceChildren(element('p', 'Enter the trainer access key to view the diary.'));
  login.elements.key.focus();
};
