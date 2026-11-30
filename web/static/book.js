import { $, api, bookingToken, dateInBerlin, element, formatAppointment, formatPrice, formatTime, link, showStatus } from './shared.js';
import { calendar, loadDays, longDay } from './calendar.js';

const form = $('#booking-form');
const fields = $('#booking-fields');
const status = $('#booking-status');
const times = $('#times');
const slotStatus = $('#slot-status');
const summary = $('#summary');
const token = bookingToken();
const picker = calendar($('#calendar'), { onPick: pickDay });
let services = [];
let catalog;
let days = {};
let day = '';
let generation = 0;

const chosenService = () => services.find(item => item.id === form.elements.service.value);
const chosenStart = () => form.querySelector('input[name="start"]:checked')?.value || '';

function serviceOption(item) {
  const label = element('label', '', 'service-option');
  const input = Object.assign(document.createElement('input'), { type: 'radio', name: 'service', value: item.id, required: true });
  const text = element('span', '', 'service-text');
  text.append(element('strong', item.name), element('span', item.duration + ' min, ' + item.format.toLowerCase()));
  label.append(input, text, element('span', formatPrice(item.price_cents), 'service-price'));
  return label;
}

function renderSummary() {
  const item = chosenService();
  const start = chosenStart();
  const rows = [element('p', item.name, 'summary-service')];
  if (start) {
    const end = new Date(Date.parse(start) + item.duration * 60000).toISOString();
    rows.push(element('p', longDay(dateInBerlin(start)) + ', ' + formatTime(start) + '–' + formatTime(end), 'summary-when'));
  } else {
    rows.push(element('p', 'Pick a day and time above.', 'summary-when muted'));
  }
  rows.push(element('p', item.duration + ' min, ' + item.format.toLowerCase()),
    element('p', formatPrice(item.price_cents), 'summary-price'),
    element('p', item.prerequisite, 'hint'));
  summary.replaceChildren(...rows);
}

function renderTimes() {
  const slots = days[day] || [];
  $('#times-title').textContent = day ? 'Free times on ' + longDay(day) : 'Free times';
  times.replaceChildren(...slots.map(slot => {
    const label = element('label', '', 'time-option');
    const input = Object.assign(document.createElement('input'), { type: 'radio', name: 'start', value: slot, required: true });
    label.append(input, element('span', formatTime(slot)));
    return label;
  }));
  slotStatus.textContent = day ? '' : 'No free times in the next 30 days. Try another session.';
  renderSummary();
}

function pickDay(next) {
  day = next;
  picker.update({ selected: day });
  renderTimes();
}

async function loadAvailability() {
  const current = ++generation;
  times.replaceChildren();
  slotStatus.textContent = 'Checking free times…';
  renderSummary();
  try {
    const service = chosenService().id;
    const loaded = await loadDays((first, last) => api('/availability?' + new URLSearchParams({ service, first, last })),
      catalog.today, catalog.last_date);
    if (current !== generation) return;
    days = loaded;
    const open = Object.keys(days).filter(key => days[key].length).sort();
    if (!open.includes(day)) day = open[0] || '';
    picker.update({ min: catalog.today, max: catalog.last_date, open: new Set(open), selected: day, month: (day || catalog.today).slice(0, 7) });
    renderTimes();
  } catch (error) {
    if (current !== generation) return;
    slotStatus.textContent = error.message;
  }
}

async function setup() {
  try {
    catalog = await api('/catalog');
    services = catalog.services;
    $('#service-options').replaceChildren(...services.map(serviceOption));
    const requested = new URLSearchParams(location.search).get('service');
    form.elements.service.value = services.some(item => item.id === requested) ? requested : 'consultation';
    fields.disabled = false;
    await loadAvailability();
  } catch (error) {
    showStatus(status, error.message, { error: true });
  }
}

function confirm(booking) {
  const item = chosenService();
  const panel = $('#confirmation');
  const sent = booking.mail?.status === 'sent';
  const when = element('p', '', 'lead');
  when.append(element('strong', item.name + ' for ' + booking.dog), ' on ' + formatAppointment(booking.start) + '.');
  $('h1').textContent = 'You’re booked in';
  document.title = 'Booking confirmed – Good Company';
  panel.replaceChildren(
    when,
    element('p', (sent ? 'We’ve emailed a confirmation to ' : 'A confirmation email is on its way to ') + form.elements.email.value + '.'),
    link('/manage#' + booking.id + '.' + token, 'Change or cancel this booking', 'button'),
    element('p', 'That link is private to you, and the confirmation email contains it too. Booking reference ' + booking.id + '.', 'hint'),
  );
  form.hidden = true;
  panel.hidden = false;
  panel.focus();
}

form.addEventListener('change', event => {
  if (event.target.name === 'service') loadAvailability();
  if (event.target.name === 'start') renderSummary();
});

$('#sample').addEventListener('click', () => {
  form.elements.owner.value = 'Sabine Kramer';
  form.elements.email.value = 'sabine@good-company.test';
  form.elements.dog.value = 'Bruno';
  form.elements.age.value = '14 months';
  form.elements.goal.value = 'Bruno gets excited when we leave the house. We’d like calmer starts on our daily walk.';
});

form.addEventListener('submit', async event => {
  event.preventDefault();
  if (fields.disabled) return;
  if (!chosenStart()) {
    showStatus(status, 'Pick a free time first.', { error: true });
    return;
  }
  const body = Object.fromEntries(new FormData(form));
  body.token = token;
  fields.disabled = true;
  status.hidden = true;
  try {
    confirm(await api('/bookings', { body }));
  } catch (error) {
    fields.disabled = false;
    showStatus(status, error.message, { error: true });
    if (error.status === 409) await loadAvailability();
  }
});

setup();
