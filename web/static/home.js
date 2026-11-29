import { api, formatPrice } from './shared.js';

try {
  const { services } = await api('/catalog');
  for (const service of services) {
    const field = document.querySelector('[data-facts="' + service.id + '"]');
    field.textContent = service.duration + ' min · ' + service.format + ' · ' + formatPrice(service.price_cents);
  }
} catch {
  for (const field of document.querySelectorAll('[data-facts]')) field.textContent = 'Check session details on the booking page.';
}
