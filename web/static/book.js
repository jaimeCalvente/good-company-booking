import { $, api, bookingToken, formatAppointment, formatPrice, link, makeSlots, showStatus } from './shared.js';

const form = $('#booking-form');
const fields = $('#booking-fields');
const status = $('#booking-status');
const { service, date, start } = form.elements;
const refresh = makeSlots({
  date, select: start, status: $('#slot-status'),
  load: (first, last) => api('/availability?' + new URLSearchParams({ service: service.value, first, last })),
});
let services = [];
const token = bookingToken();

function chooseService() {
  const selected = services.find(item => item.id === service.value);
  $('#service-title').textContent = selected.name;
  $('#service-facts').textContent = selected.duration + ' min · ' + selected.format + ' · ' + formatPrice(selected.price_cents);
  $('#service-requirement').textContent = selected.prerequisite;
  refresh({ findNext: true });
}

async function setup() {
  try {
    const catalog = await api('/catalog');
    services = catalog.services;
    service.replaceChildren(...services.map(item => new Option(item.name, item.id)));
    const requested = new URLSearchParams(location.search).get('service');
    service.value = services.some(item => item.id === requested) ? requested : 'consultation';
    date.min = catalog.today;
    date.max = catalog.last_date;
    date.value = catalog.today;
    fields.disabled = false;
    chooseService();
  } catch (error) {
    showStatus(status, error.message, { error: true });
  }
}

service.addEventListener('change', chooseService);
date.addEventListener('change', () => refresh());
$('#sample').addEventListener('click', () => {
  form.elements.owner.value = 'Sabine Kramer';
  form.elements.email.value = 'sabine@good-company.test';
  form.elements.dog.value = 'Bruno';
  form.elements.age.value = '14 months';
  form.elements.goal.value = 'Bruno gets excited when we leave the house. We’d like to practise calmer starts on our daily walk.';
  form.elements.owner.focus();
});

form.addEventListener('submit', async event => {
  event.preventDefault();
  if (fields.disabled) return;
  if (!start.value || start.disabled) {
    showStatus(status, 'Choose an available time.', { error: true });
    return;
  }
  const body = Object.fromEntries(new FormData(form));
  delete body.date;
  body.token = token;
  fields.disabled = true;
  status.hidden = true;
  try {
    const booking = await api('/bookings', { body });
    const href = '/manage#' + booking.id + '.' + token;
    fields.hidden = true;
    showStatus(status, 'Confirmed for ' + booking.dog + ' · ' + formatAppointment(booking.start) + ' Berlin time.');
    status.classList.add('confirmation');
    const mailStatus = booking.mail?.status === 'sent' ? 'Confirmation delivered to the local test inbox.' : 'Confirmation queued for the local test inbox.';
    const details = document.createElement('p');
    details.textContent = 'Reference ' + booking.id + '. ' + mailStatus;
    status.append(details, link(href, 'Open your private booking'));
  } catch (error) {
    fields.disabled = false;
    showStatus(status, error.message, { error: true });
    if (error.status === 409) await refresh();
  }
});

setup();
