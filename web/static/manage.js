import { $, api, bookingKey, dateInBerlin, element, formatAppointment, formatPrice, formatTime, showStatus } from './shared.js';
import { calendar, loadDays, longDay } from './calendar.js';

const lookup = $('#find-form');
const move = $('#move-form');
const dialog = $('#cancel-dialog');
const view = $('#booking');
const actions = $('#actions');
const status = $('#manage-status');
const times = $('#times');
const slotStatus = $('#slot-status');
const picker = calendar($('#calendar'), { onPick: pickDay });
let key;
let current;
let catalog;
let days = {};
let day = '';
let updating = false;
let generation = 0;
const path = () => '/bookings/' + key[1];
const options = () => ({ token: key[2] });

const mailLabels = {
  sent: 'Sent', pending: 'Waiting to send', failed: 'Could not be sent', unknown: 'Sending could not be confirmed',
};

function render(data) {
  current = data;
  const cancelled = data.status === 'cancelled';
  $('#booking-state').textContent = cancelled ? 'Cancelled' : 'Confirmed';
  $('#booking-state').classList.toggle('is-cancelled', cancelled);
  $('#service-title').textContent = data.service_name + ' for ' + data.dog;
  $('#booking-when').textContent = formatAppointment(data.start);
  const rows = [
    ['Length', data.duration + ' minutes'],
    ['Price', formatPrice(data.price_cents)],
    ['Booked by', data.owner],
    ['Confirmation email', mailLabels[data.mail?.status] || 'Not sent'],
    ['Reference', data.id],
  ];
  $('#summary').replaceChildren(...rows.map(([term, detail]) => {
    const row = element('div');
    row.append(element('dt', term), element('dd', detail));
    return row;
  }));
  lookup.hidden = true;
  view.hidden = false;
  actions.hidden = !data.can_change;
  $('#mail-check').hidden = !data.mail;
}

function renderTimes() {
  const slots = (days[day] || []).filter(slot => slot !== current.start);
  $('#times-title').textContent = day ? 'Free times on ' + longDay(day) : 'Free times';
  times.replaceChildren(...slots.map(slot => {
    const label = element('label', '', 'time-option');
    label.append(Object.assign(document.createElement('input'), { type: 'radio', name: 'start', value: slot, required: true }),
      element('span', formatTime(slot)));
    return label;
  }));
  slotStatus.textContent = slots.length ? '' : 'No other free times on this day.';
}

function pickDay(next) {
  day = next;
  picker.update({ selected: day });
  renderTimes();
}

async function loadAvailability() {
  const request = ++generation;
  slotStatus.textContent = 'Checking free times…';
  const loaded = await loadDays((first, last) => api(path() + '/availability?' + new URLSearchParams({ first, last }), options()),
    catalog.today, catalog.last_date);
  if (request !== generation) return;
  days = loaded;
  const open = Object.keys(days).filter(key => days[key].some(slot => slot !== current.start)).sort();
  const booked = dateInBerlin(current.start);
  if (!open.includes(day)) day = open.includes(booked) ? booked : open[0] || '';
  picker.update({ min: catalog.today, max: catalog.last_date, open: new Set(open), selected: day, month: (day || catalog.today).slice(0, 7) });
  renderTimes();
}

async function openBooking(value) {
  key = bookingKey(value);
  if (!key) {
    showStatus(status, 'That doesn’t look like a booking link. Copy the whole link from your confirmation email.', { error: true });
    return;
  }
  status.hidden = true;
  lookup.querySelector('button').disabled = true;
  try {
    const [booking, info] = await Promise.all([api(path(), options()), api('/catalog')]);
    catalog = info;
    history.replaceState(null, '', '/manage#' + key[0]);
    render(booking);
    if (booking.can_change) await loadAvailability();
  } catch (error) {
    showStatus(status, error.message, { error: true });
  } finally {
    lookup.querySelector('button').disabled = false;
  }
}

async function change(action, details, message) {
  if (updating) return;
  updating = true;
  actions.setAttribute('inert', '');
  try {
    render(await api(path() + '/' + action, { ...options(), body: { ...details, version: current.version } }));
    showStatus(status, message);
    if (current.can_change) await loadAvailability();
  } catch (error) {
    showStatus(status, error.message, { error: true });
    if (error.status === 409) {
      try {
        render(await api(path(), options()));
        if (current.can_change) await loadAvailability();
      } catch {
        // Keep the original error visible if the refresh also fails.
      }
    }
  } finally {
    updating = false;
    actions.removeAttribute('inert');
  }
}

lookup.addEventListener('submit', event => { event.preventDefault(); openBooking(lookup.elements.link.value); });
move.addEventListener('submit', event => {
  event.preventDefault();
  const start = move.querySelector('input[name="start"]:checked')?.value;
  if (start) change('reschedule', { start }, 'New time saved. We’ve emailed you the update.');
  else showStatus(status, 'Pick a new time first.', { error: true });
});
$('#cancel-open').addEventListener('click', () => {
  dialog.returnValue = '';
  dialog.showModal();
});
dialog.addEventListener('close', () => {
  if (dialog.returnValue === 'cancel') change('cancel', {}, 'Booking cancelled. The time is free again.');
});
$('#mail-check').addEventListener('click', async () => {
  if (updating) return;
  updating = true;
  try {
    render(await api(path(), options()));
    showStatus(status, 'Email status updated.');
  } catch (error) {
    showStatus(status, error.message, { error: true });
  } finally {
    updating = false;
  }
});
if (location.hash) openBooking(location.hash);
