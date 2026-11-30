import { api, formatPrice } from './shared.js';

try {
  const { services } = await api('/catalog');
  for (const service of services) {
    const field = document.querySelector('[data-facts="' + service.id + '"]');
    if (!field) continue;
    field.replaceChildren(
      Object.assign(document.createElement('strong'), { textContent: formatPrice(service.price_cents) }),
      document.createElement('br'),
      service.duration + ' min, ' + service.format.toLowerCase(),
    );
  }
} catch {
  for (const field of document.querySelectorAll('[data-facts]')) field.textContent = 'See the booking page for prices.';
}
