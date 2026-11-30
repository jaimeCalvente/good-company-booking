import { addDays, element } from './shared.js';

/** The availability API returns at most 14 days per request, so load longer ranges in parallel chunks. */
export async function loadDays(load, first, last) {
  const ranges = [];
  for (let start = first; start <= last; start = addDays(start, 14)) {
    ranges.push([start, [addDays(start, 13), last].sort()[0]]);
  }
  const parts = await Promise.all(ranges.map(([from, to]) => load(from, to)));
  return Object.assign({}, ...parts.map(part => part.days));
}

const monthTitle = new Intl.DateTimeFormat('en-GB', { month: 'long', year: 'numeric', timeZone: 'UTC' });
const dayTitle = new Intl.DateTimeFormat('en-GB', { weekday: 'long', day: 'numeric', month: 'long', timeZone: 'UTC' });
const weekdays = ['Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa', 'Su'];

const asDate = day => new Date(day + 'T00:00:00Z');
export const longDay = day => dayTitle.format(asDate(day));

function shiftMonth(month, by) {
  const date = asDate(month + '-01');
  date.setUTCMonth(date.getUTCMonth() + by);
  return date.toISOString().slice(0, 7);
}

/**
 * A month grid of day buttons. Only days in `open` can be picked.
 * update({ min, max, open, selected, month }) redraws; onPick(day) fires on a click.
 */
export function calendar(root, { onPick }) {
  const state = { min: '', max: '', open: new Set(), selected: '', month: '' };
  root.classList.add('calendar');

  function navButton(label, by, disabled) {
    const button = element('button', by < 0 ? '‹' : '›', 'cal-nav');
    button.type = 'button';
    button.setAttribute('aria-label', label);
    button.disabled = disabled;
    button.addEventListener('click', () => { state.month = shiftMonth(state.month, by); draw(); });
    return button;
  }

  function draw() {
    const { month } = state;
    const header = element('div', '', 'cal-header');
    const title = element('p', monthTitle.format(asDate(month + '-01')), 'cal-title');
    title.setAttribute('aria-live', 'polite');
    header.append(navButton('Previous month', -1, month <= state.min.slice(0, 7)), title,
      navButton('Next month', 1, month >= state.max.slice(0, 7)));

    const grid = element('div', '', 'cal-grid');
    for (const name of weekdays) {
      const head = element('span', name, 'cal-weekday');
      head.setAttribute('aria-hidden', 'true');
      grid.append(head);
    }
    const first = asDate(month + '-01');
    const blanks = (first.getUTCDay() + 6) % 7;
    for (let index = 0; index < blanks; index++) grid.append(element('span', '', 'cal-blank'));
    for (let date = first; date.toISOString().slice(0, 7) === month; date.setUTCDate(date.getUTCDate() + 1)) {
      const day = date.toISOString().slice(0, 10);
      const button = element('button', String(date.getUTCDate()), 'cal-day');
      button.type = 'button';
      button.dataset.day = day;
      const open = state.open.has(day);
      button.disabled = !open;
      button.setAttribute('aria-label', longDay(day) + (open ? '' : ', no free times'));
      button.setAttribute('aria-pressed', String(day === state.selected));
      if (open) button.addEventListener('click', () => onPick(day));
      grid.append(button);
    }
    root.replaceChildren(header, grid);
  }

  return {
    update(next) {
      Object.assign(state, next);
      if (!state.month) state.month = (state.selected || state.min).slice(0, 7);
      draw();
    },
  };
}
