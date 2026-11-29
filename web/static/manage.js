import { $, api, bookingKey, dateInBerlin, element, formatAppointment, formatPrice, makeSlots, showStatus } from './shared.js';

const lookup = $('#find-form');
const move = $('#move-form');
const dialog = $('#cancel-dialog');
const actions = $('#actions');
const status = $('#manage-status');
const mailCheck = $('#mail-check');
const { date, start } = move.elements;
let key;
let current;
let updating = false;
const path = () => '/bookings/' + key[1];
const options = () => ({ token: key[2] });
const refresh = makeSlots({
  date, select: start, status: $('#slot-status'), exclude: () => current.start,
  load: (first, last) => api(path() + '/availability?' + new URLSearchParams({ first, last }), options()),
});

function render(data) {
  current = data;
  $('#service-title').textContent = data.service_name;
  const mailLabels = { sent: 'Delivered', pending: 'Queued for delivery', failed: 'Delivery failed', unknown: 'Delivery could not be verified' };
  const rows = [
    ['Status', data.status === 'cancelled' ? 'Cancelled' : 'Confirmed'],
    ['For', data.dog + ' · ' + data.owner],
    ['When', formatAppointment(data.start) + ' Berlin time'],
    ['Session', data.duration + ' min · ' + formatPrice(data.price_cents)],
    ['Reference', data.id],
    ['Local test inbox', mailLabels[data.mail?.status] || 'No message'],
  ];
  $('#summary').replaceChildren(...rows.map(([term, detail]) => {
    const row = element('div');
    row.append(element('dt', term), element('dd', detail));
    return row;
  }));
  lookup.hidden = true;
  actions.hidden = !data.can_change;
  mailCheck.hidden = !data.mail;
}

async function openBooking(value) {
  key = bookingKey(value);
  if (!key) {
    showStatus(status, 'Paste the private link from your confirmation.', { error: true });
    return;
  }
  status.hidden = true;
  lookup.querySelector('button').disabled = true;
  try {
    const [booking, catalog] = await Promise.all([api(path(), options()), api('/catalog')]);
    history.replaceState(null, '', '/manage#' + key[0]);
    render(booking);
    if (booking.can_change) {
      date.min = catalog.today;
      date.max = catalog.last_date;
      date.value = dateInBerlin(booking.start);
      await refresh();
    }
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
    if (current.can_change) await refresh();
  } catch (error) {
    showStatus(status, error.message, { error: true });
    if (error.status === 409) {
      try {
        render(await api(path(), options()));
        if (current.can_change) await refresh();
      } catch {
        // Keep the mutation error visible if the refresh also fails.
      }
    }
  } finally {
    updating = false;
    actions.removeAttribute('inert');
  }
}

lookup.addEventListener('submit', event => { event.preventDefault(); openBooking(lookup.elements.link.value); });
date.addEventListener('change', () => refresh());
move.addEventListener('submit', event => {
  event.preventDefault();
  if (start.value) change('reschedule', { start: start.value }, 'New time confirmed.');
});
$('#cancel-open').onclick = () => {
  dialog.returnValue = '';
  dialog.showModal();
};
dialog.addEventListener('close', () => {
  if (dialog.returnValue === 'cancel') change('cancel', {}, 'Appointment cancelled. The time is available again.');
});
mailCheck.onclick = async () => {
  if (updating) return;
  updating = true;
  mailCheck.disabled = true;
  actions.setAttribute('inert', '');
  try {
    render(await api(path(), options()));
    showStatus(status, 'Booking details refreshed.');
  } catch (error) {
    showStatus(status, error.message, { error: true });
  } finally {
    actions.removeAttribute('inert');
    mailCheck.disabled = false;
    updating = false;
  }
};
if (location.hash) openBooking(location.hash);
